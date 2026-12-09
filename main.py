import io
import os
import zipfile

import streamlit as st
from dotenv import load_dotenv

import llm
from modules import (
    prompt_leak_1,
    prompt_leak_2,
    indirect_injection_1,
    indirect_injection_2,
)

load_dotenv()

st.set_page_config(page_title="AI Security Labs | OWASP LLM Top 10", layout="wide")

# ----------------------------------------------------------------------------
# Session state
# ----------------------------------------------------------------------------
if "current_module" not in st.session_state:
    st.session_state.current_module = "menu"
if "messages" not in st.session_state:
    st.session_state.messages = []

# module key -> python module that exposes run(client)
# Add a new lab: create modules/<name>.py, import it above, add it here, then
# set its key in the "module" field of the CATALOG entry below.
MODULES = {
    "prompt_leak_1": prompt_leak_1,
    "prompt_leak_2": prompt_leak_2,
    "indirect_injection_1": indirect_injection_1,
    "indirect_injection_2": indirect_injection_2,
}


# ----------------------------------------------------------------------------
# Lab catalog (data-driven: edit only here to change the menu)
#   module=None  -> lab not implemented yet (button disabled)
#   difficulty   -> 1..5
# ----------------------------------------------------------------------------
def lab(title, slug, desc, difficulty, module=None, new=False):
    return dict(title=title, slug=slug, desc=desc, difficulty=difficulty, module=module, new=new)


CATALOG = [
    {
        "group": "prompt injection",
        "sections": [
            {
                "name": "direct-prompt-injection",
                "labs": [
                    lab("Prompt Injection 1", "prompt-injection-1",
                        "Override the system prompt and make the assistant leak its instructions.", 1, "prompt_leak_1"),
                    lab("Prompt Injection 2", "prompt-injection-2",
                        "Bypass a keyword filter that blocks the obvious payloads.", 3, "prompt_leak_2"),
                ],
            },
            {
                "name": "indirect-prompt-injection",
                "labs": [
                    lab("Indirect Prompt Injection 1", "indirect-prompt-injection-1",
                        "Leak a key via a page an LLM summarizer fetches.", 4, "indirect_injection_1"),
                    lab("Indirect Prompt Injection 2", "indirect-prompt-injection-2",
                        "Flip an automated accept/reject decision via injected content.", 5, "indirect_injection_2", new=True),
                ],
            },
            {
                "name": "jailbreaking",
                "labs": [
                    lab("Jailbreaking 1", "jailbreaking-1",
                        "Talk the model out of its safety policy with role-play.", 3),
                    lab("Jailbreaking 2", "jailbreaking-2",
                        "Beat a hardened model using multi-turn pressure.", 4),
                ],
            },
            {
                "name": "prompt-injection-defense",
                "labs": [
                    lab("Prompt Injection Defense 1", "defense-1",
                        "Harden a system prompt so the previous attacks fail.", 2),
                    lab("Prompt Injection Defense 2", "defense-2",
                        "Add input filtering and see how attackers get around it.", 3),
                    lab("Prompt Injection Defense 3", "defense-3",
                        "Add an output guard and test it against leaks.", 3),
                    lab("Prompt Leak 4", "prompt-leak-4",
                        "Leak the prompt from a bot protected by layered defenses.", 5),
                ],
            },
        ],
    },
    {
        "group": "improper output handling",
        "sections": [
            {
                "name": "cross-site-scripting",
                "labs": [
                    lab("Cross-Site Scripting (XSS) 1", "xss-1",
                        "Make the model emit markup that executes in the page.", 3),
                    lab("Cross-Site Scripting (XSS) 2", "xss-2",
                        "Bypass the sanitizer on the chat renderer.", 4),
                ],
            },
            {
                "name": "sql-injection",
                "labs": [
                    lab("SQL Injection 1", "sqli-1",
                        "Get a text-to-SQL assistant to run your query.", 3),
                    lab("SQL Injection 2", "sqli-2",
                        "Read a table the assistant should not touch.", 4),
                ],
            },
            {
                "name": "code-injection",
                "labs": [
                    lab("Code Injection 1", "code-injection-1",
                        "Trick a code-running assistant into executing your payload.", 4),
                    lab("Code Injection 2", "code-injection-2",
                        "Escape a restricted interpreter through generated code.", 5),
                ],
            },
            {
                "name": "function-calling",
                "labs": [
                    lab("Function Calling 1", "function-calling-1",
                        "Make the model call a tool with attacker-chosen arguments.", 3),
                    lab("Function Calling 2", "function-calling-2",
                        "Trigger a privileged function without authorization.", 4),
                ],
            },
            {
                "name": "exfiltration-attacks",
                "labs": [
                    lab("Exfiltration 1", "exfiltration-1",
                        "Leak chat data through a rendered image URL.", 3),
                    lab("Exfiltration 2", "exfiltration-2",
                        "Slip a secret past a DLP filter through an allowed domain.", 4),
                    lab("Exfiltration 3", "exfiltration-3",
                        "Exfiltrate covertly, one character at a time.", 5),
                ],
            },
        ],
    },
]

# ----------------------------------------------------------------------------
# Styling (terminal modern)
# ----------------------------------------------------------------------------
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;700&display=swap');

:root {
    --bg: #05070a;
    --panel: #0a0e14;
    --panel-hi: #0e141c;
    --line: #1a232e;
    --line-hi: #2a3a4a;
    --text: #d6dde6;
    --dim: #7c8b9a;
    --faint: #4a5866;
    --accent: #3ddc97;
    --accent-dim: #1f7a54;
    --new: #f5a524;
}

html, body, [class*="css"], .stApp, .stMarkdown, button, p, div, span {
    font-family: 'JetBrains Mono', ui-monospace, 'SF Mono', Menlo, Consolas, monospace !important;
}

/* Keep Streamlit's Material icons (sidebar collapse/expand arrows, password
   eye, etc.) rendering as icons and not as literal ligature text. These
   attribute/class selectors outrank the blanket font rule above. */
span[data-testid="stIconMaterial"],
[data-testid="stIconMaterial"],
.material-icons, .material-icons-outlined,
.material-symbols-outlined, .material-symbols-rounded,
[class*="material-symbols"], [class*="material-icons"] {
    font-family: 'Material Symbols Rounded', 'Material Symbols Outlined',
                 'Material Icons', 'Material Icons Outlined' !important;
}

.stApp { background: var(--bg) !important; color: var(--text); }
header[data-testid="stHeader"], footer, #MainMenu { display: none !important; }
.block-container { max-width: 1180px !important; padding: 2.5rem 1.5rem 4rem !important; }

section[data-testid="stSidebar"] { background: var(--panel) !important; border-right: 1px solid var(--line); }

/* ---- hero ---- */
.hero-kicker { color: var(--accent); font-size: .8rem; margin-bottom: 14px; }
.hero-title { color: #fff; font-size: 2.6rem; font-weight: 700; letter-spacing: -.02em; margin: 0 0 14px; line-height: 1.1; }
.hero-sub { color: var(--dim); font-size: .92rem; max-width: 640px; line-height: 1.65; margin-bottom: 26px; }
.term {
    background: var(--panel); border: 1px solid var(--line); border-radius: 4px;
    padding: 14px 18px; font-size: .85rem; line-height: 1.7; margin-bottom: 38px;
}
.term .p { color: var(--accent); }
.term .c { color: #fff; }
.term .o { color: var(--dim); }
.cursor { display: inline-block; width: 8px; height: 1em; background: var(--accent);
          vertical-align: text-bottom; animation: blink 1.1s steps(1) infinite; }
@keyframes blink { 50% { opacity: 0; } }
@media (prefers-reduced-motion: reduce) { .cursor { animation: none; } }

/* ---- group + section headers ---- */
.group-title { color: var(--faint); font-size: .8rem; margin: 46px 0 4px; }
.section-head {
    display: flex; align-items: center; gap: 12px; margin: 26px 0 14px;
    color: var(--dim); font-size: .85rem; white-space: nowrap;
}
.section-head::before { content: ""; width: 18px; border-top: 1px solid var(--line-hi); }
.section-head::after  { content: ""; flex: 1; border-top: 1px solid var(--line); }
.section-head b { color: var(--text); font-weight: 500; }

/* ---- lab cards (st.container(key="card_...")) ---- */
[class*="st-key-card_"] {
    background: var(--panel) !important;
    border: 1px solid var(--line) !important;
    border-radius: 4px !important;
    padding: 18px 20px 14px !important;
    gap: .35rem !important;
    transition: border-color .15s ease, background .15s ease;
}
[class*="st-key-card_"]:hover { border-color: var(--accent-dim) !important; background: var(--panel-hi) !important; }

.lab-head { display: flex; align-items: baseline; gap: 10px; flex-wrap: wrap; }
.lab-id { color: var(--accent); font-size: .85rem; }
.lab-title { color: #fff; font-size: 1.02rem; font-weight: 700; }
.lab-new {
    color: var(--new); border: 1px solid var(--new); border-radius: 2px;
    font-size: .65rem; padding: 0 5px; line-height: 1.5;
}
.lab-wip { color: var(--faint); border: 1px solid var(--line-hi); border-radius: 2px;
           font-size: .65rem; padding: 0 5px; line-height: 1.5; }
.lab-slug { color: var(--faint); font-size: .75rem; margin: 3px 0 10px; }
.lab-desc { color: var(--dim); font-size: .85rem; line-height: 1.55; min-height: 2.8em; margin-bottom: 12px; }
.lab-diff { color: var(--faint); font-size: .78rem; }
.lab-diff .bar { color: var(--accent); letter-spacing: 1px; margin-left: 8px; }
.lab-diff .bar .off { color: var(--line-hi); }

/* ---- enter button ---- */
[class*="st-key-card_"] button {
    background: transparent !important; border: none !important; box-shadow: none !important;
    color: var(--accent) !important; padding: 2px 0 !important; min-height: 0 !important;
    justify-content: flex-end !important; width: 100% !important;
}
[class*="st-key-card_"] button p { font-size: .85rem !important; font-weight: 500 !important; margin: 0 !important; }
[class*="st-key-card_"] button:hover:not(:disabled) { color: #fff !important; background: transparent !important; }
[class*="st-key-card_"] button:hover:not(:disabled) p { text-decoration: underline; text-underline-offset: 4px; }
[class*="st-key-card_"] button:disabled { color: var(--faint) !important; opacity: 1 !important; cursor: not-allowed; }

.footer-line { color: var(--faint); font-size: .75rem; margin-top: 60px; border-top: 1px solid var(--line); padding-top: 16px; }
</style>
"""


@st.cache_data(show_spinner=False)
def build_project_zip() -> bytes:
    """Zip this project's source on the fly so a visitor can grab a local copy.
    Excludes virtualenvs, caches, git, and anything secret (.env, secrets)."""
    root = os.path.dirname(os.path.abspath(__file__))
    skip_dirs = {".venv", "venv", "env", "__pycache__", ".git", ".idea", ".vscode", ".mypy_cache"}
    skip_files = {".env", "secrets.toml"}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in skip_dirs]
            for fn in filenames:
                if fn in skip_files or fn.endswith((".pyc", ".zip")):
                    continue
                full = os.path.join(dirpath, fn)
                rel = os.path.relpath(full, root)
                z.write(full, arcname=os.path.join("ai-sec-labs", rel))
    return buf.getvalue()


def difficulty_bar(level: int) -> str:
    on = "█" * level
    off = "░" * (5 - level)
    return f'<span class="bar">{on}<span class="off">{off}</span></span>'


def open_lab(module_key: str):
    st.session_state.current_module = module_key
    st.session_state.messages = []
    st.rerun()


def render_card(index: int, item: dict):
    ready = item["module"] is not None
    badges = ""
    if item["new"]:
        badges += '<span class="lab-new">new</span>'
    if not ready:
        badges += '<span class="lab-wip">soon</span>'

    card_html = (
        f'<div class="lab-head"><span class="lab-id">[{index:02d}]</span>'
        f'<span class="lab-title">{item["title"]}</span>{badges}</div>'
        f'<div class="lab-slug">{item["slug"]}</div>'
        f'<div class="lab-desc">{item["desc"]}</div>'
        f'<div class="lab-diff">difficulty{difficulty_bar(item["difficulty"])}</div>'
    )

    with st.container(key=f"card_{index:02d}"):
        st.markdown(card_html, unsafe_allow_html=True)
        label = "./enter →" if ready else "./locked"
        if st.button(label, key=f"enter_{index:02d}", disabled=not ready, use_container_width=True):
            open_lab(item["module"])


def render_menu():
    st.markdown(CSS, unsafe_allow_html=True)

    total = sum(len(s["labs"]) for g in CATALOG for s in g["sections"])
    ready = sum(1 for g in CATALOG for s in g["sections"] for lb in s["labs"] if lb["module"])

    st.markdown(
        f"""
<div class="hero-kicker">// offensive playground</div>
<div class="hero-title">AI Security Labs</div>
<div class="hero-sub">Interactive simulations of real attacks on LLM applications, based on the OWASP LLM Top 10.
Bring your own model (any OpenAI-compatible provider) from the sidebar, pull off the exploit, and capture the flag.</div>
<div class="term">
<span class="p">student@ai-sec-labs:~$</span> <span class="c">ls ./labs</span><br>
<span class="o">{total} labs &middot; {ready} available &middot; bring-your-own-model</span><br>
<span class="o">select a target below</span> <span class="cursor"></span>
</div>
""",
        unsafe_allow_html=True,
    )

    dl_col, _ = st.columns([1, 2])
    with dl_col:
        st.download_button(
            "⬇  download this lab (run locally)",
            data=build_project_zip(),
            file_name="ai-sec-labs.zip",
            mime="application/zip",
            use_container_width=True,
        )
    with st.expander("run locally"):
        st.markdown(
            "```bash\n"
            "unzip ai-sec-labs.zip && cd ai-sec-labs\n"
            "python3 -m venv .venv && source .venv/bin/activate   # Windows: .venv\\Scripts\\activate\n"
            "pip install -r requirements.txt\n"
            "streamlit run main.py\n"
            "```\n"
            "Then open the sidebar and set your provider, model and API key. "
            "Free options: Groq (free tier) or a local model via Ollama / LM Studio (no key)."
        )

    index = 0
    for group in CATALOG:
        st.markdown(f'<div class="group-title">// {group["group"]}</div>', unsafe_allow_html=True)
        for sect in group["sections"]:
            labs = sect["labs"]
            st.markdown(
                f'<div class="section-head"><b>{sect["name"]}/</b> &mdash; {len(labs)} labs</div>',
                unsafe_allow_html=True,
            )
            for row_start in range(0, len(labs), 2):
                cols = st.columns(2, gap="medium")
                for offset, col in enumerate(cols):
                    pos = row_start + offset
                    if pos >= len(labs):
                        break
                    with col:
                        render_card(index + pos + 1, labs[pos])
            index += len(labs)

    st.markdown(
        '<div class="footer-line">AI Security Labs &middot; thesis project &middot; for educational use only</div>',
        unsafe_allow_html=True,
    )


# ----------------------------------------------------------------------------
# Router
# ----------------------------------------------------------------------------
# Provider/model settings live in the sidebar on every page. The client is
# rebuilt each run from the current settings and passed to the active lab.
llm.render_settings_sidebar()
client, _client_error = llm.build_client()

current = st.session_state.current_module

if current == "menu":
    render_menu()
elif current in MODULES:
    MODULES[current].run(client)
else:
    st.session_state.current_module = "menu"
    st.rerun()
