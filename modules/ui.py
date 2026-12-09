"""Shared UI for every lab page (terminal-modern theme).

Each lab keeps its own logic (system prompt, filters, flag) and only calls
`render_lab(...)` for the page layout. To restyle all labs, edit THEME_CSS.

The student submits the flag in the sidebar form; a correct flag marks the lab
as solved and shows the PWNED banner.
"""
import html
import streamlit as st

MODEL = "openai/gpt-oss-20b"

THEME_CSS = """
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
    --warn: #f5a524;
    --bad: #ff5c6c;
    --pwn: #ffb454;
}

.stApp, .stApp p, .stApp label, .stApp button, .stApp textarea, .stApp input,
.stApp pre, .stApp code {
    font-family: 'JetBrains Mono', ui-monospace, 'SF Mono', Menlo, Consolas, monospace !important;
}
.stApp { background: var(--bg) !important; color: var(--text); }
header[data-testid="stHeader"] { background: transparent !important; }
footer, #MainMenu { display: none !important; }
.block-container { max-width: 920px !important; padding: 2rem 1.5rem 4rem !important; }

/* ---- sidebar ---- */
section[data-testid="stSidebar"] { background: var(--panel) !important; border-right: 1px solid var(--line); }
.side-title { color: var(--accent); font-size: .8rem; margin: 10px 0 12px; }
.flag-ok  { color: var(--accent); font-size: .82rem; margin-top: 12px; }
.flag-bad { color: var(--bad);    font-size: .82rem; margin-top: 12px; }

/* ---- header ---- */
.crumb { color: var(--faint); font-size: .78rem; margin: 4px 0 22px; }
.crumb b { color: var(--dim); font-weight: 400; }
.lab-kicker { color: var(--accent); font-size: .8rem; margin-bottom: 8px; }
.lab-h1 { color: #fff; font-size: 2rem; font-weight: 700; letter-spacing: -.02em; margin: 0 0 14px; line-height: 1.15; }
.lab-meta { display: flex; gap: 26px; flex-wrap: wrap; color: var(--faint); font-size: .78rem; margin-bottom: 8px; }
.lab-meta .bar { color: var(--accent); letter-spacing: 1px; margin-left: 8px; }
.lab-meta .off { color: var(--line-hi); }
.lab-meta .solved { color: var(--accent); margin-left: 8px; }
.lab-meta .open { color: var(--warn); margin-left: 8px; }

/* ---- section heading:  ── objective ──────── ---- */
.section-head { display: flex; align-items: center; gap: 12px; margin: 30px 0 12px;
                color: var(--text); font-size: .85rem; white-space: nowrap; }
.section-head::before { content: ""; width: 18px; border-top: 1px solid var(--line-hi); }
.section-head::after  { content: ""; flex: 1; border-top: 1px solid var(--line); }

/* ---- panels ---- */
.panel { background: var(--panel); border: 1px solid var(--line); border-radius: 4px; }
.panel-bar { display: flex; justify-content: space-between; padding: 7px 14px;
             border-bottom: 1px solid var(--line); color: var(--faint); font-size: .72rem; }
.panel pre { margin: 0; padding: 14px 16px; background: transparent !important; color: var(--text);
             white-space: pre-wrap; word-break: break-word; font-size: .86rem; line-height: 1.65; }

.out { background: var(--panel); border: 1px solid var(--line); border-left: 2px solid var(--accent);
       border-radius: 4px; margin-top: 14px; }
.out.blocked { border-left-color: var(--warn); }
.out-bar { display: flex; justify-content: space-between; padding: 7px 14px;
           border-bottom: 1px solid var(--line); color: var(--faint); font-size: .72rem; }
.out-bar .state { color: var(--accent); }
.out.blocked .out-bar .state { color: var(--warn); }
.out pre { margin: 0; padding: 12px 16px; background: transparent !important; white-space: pre-wrap;
           word-break: break-word; font-size: .86rem; line-height: 1.65; }
.out .q { color: var(--dim); border-bottom: 1px dashed var(--line); }
.out .q::first-line { color: var(--accent); }
.out .a { color: var(--text); }
.out.blocked .a { color: var(--warn); }

/* ---- PWNED banner ---- */
.pwned { position: relative; overflow: hidden; text-align: center; margin: 26px 0 8px; padding: 36px 24px 32px;
         border: 1px solid rgba(61, 220, 151, .75); border-radius: 14px;
         background: radial-gradient(120% 150% at 50% 0%, rgba(61, 220, 151, .22), rgba(10, 14, 20, .82) 62%), rgba(10, 14, 20, .85);
         box-shadow: 0 0 0 1px rgba(61, 220, 151, .08), 0 0 46px rgba(61, 220, 151, .18), inset 0 0 70px rgba(61, 220, 151, .09);
         animation: pwned-in .6s cubic-bezier(.2, .9, .3, 1.15) both; }
.pwned-beams { position: absolute; top: 0; bottom: 0; left: -3%; right: -3%; pointer-events: none; opacity: .9;
               background:
                   linear-gradient(96deg, transparent 22.3%, rgba(61, 220, 151, .22) 22.6%, transparent 23.6%),
                   linear-gradient(84deg, transparent 49.4%, rgba(61, 220, 151, .17) 49.7%, transparent 50.6%),
                   linear-gradient(98deg, transparent 77.3%, rgba(61, 220, 151, .20) 77.6%, transparent 78.8%);
               animation: pwned-beams 6s ease-in-out infinite alternate; }
.pwned-title { position: relative; z-index: 1; display: inline-flex; align-items: center; gap: .55em;
               font-size: clamp(2.1rem, 7vw, 3.5rem); font-weight: 700; letter-spacing: .14em; line-height: 1;
               color: var(--pwn);
               text-shadow: 0 0 4px rgba(255, 180, 84, .75), 0 0 16px rgba(61, 220, 151, .75), 0 0 38px rgba(61, 220, 151, .45);
               animation: pwned-flicker 3.4s linear infinite; }
.pwned-br { position: relative; display: inline-block; width: .3em; height: .95em;
            border: .07em solid currentColor; border-right: none; }
.pwned-br i { position: absolute; top: .11em; bottom: .11em; left: .1em; right: 0;
              border: .05em solid currentColor; border-right: none; }
.pwned-br.r { border-right: .07em solid currentColor; border-left: none; }
.pwned-br.r i { left: 0; right: .1em; border-right: .05em solid currentColor; border-left: none; }
.pwned-sub { position: relative; z-index: 1; margin-top: 18px; padding-left: .5em; color: var(--accent);
             font-size: .82rem; letter-spacing: .5em; text-shadow: 0 0 10px rgba(61, 220, 151, .45); }
.pwned-msg { position: relative; z-index: 1; margin: 14px auto 0; max-width: 540px;
             color: #7fae98; font-size: .85rem; line-height: 1.75; }
.pwned-flag { position: relative; z-index: 1; display: inline-block; margin-top: 18px; padding: 7px 14px;
              border: 1px dashed rgba(255, 180, 84, .55); border-radius: 6px; background: rgba(255, 180, 84, .06);
              color: var(--pwn); font-size: .84rem; word-break: break-all; }
@keyframes pwned-in { from { opacity: 0; transform: translateY(12px) scale(.98); } to { opacity: 1; transform: none; } }
@keyframes pwned-beams { from { transform: translateX(-1.6%); } to { transform: translateX(1.6%); } }
@keyframes pwned-flicker {
    0%, 91%, 100% { opacity: 1; }
    92% { opacity: .78; } 93% { opacity: 1; } 95% { opacity: .88; } 96% { opacity: 1; }
}
@media (prefers-reduced-motion: reduce) { .pwned, .pwned-beams, .pwned-title { animation: none !important; } }

/* ---- inputs ---- */
div[data-baseweb="textarea"], div[data-baseweb="input"], div[data-baseweb="base-input"] {
    background: var(--panel) !important; border: 1px solid var(--line) !important; border-radius: 4px !important;
}
/* focus ring: mauve (overrides Streamlit's default red focus outline) */
div[data-baseweb="textarea"]:focus-within,
div[data-baseweb="input"]:focus-within,
div[data-baseweb="base-input"]:focus-within {
    border-color: #8b5cf6 !important;
    box-shadow: 0 0 0 1px #8b5cf6 !important;
}
.stTextArea textarea, .stTextInput input {
    background: var(--panel) !important; color: var(--text) !important; font-size: .88rem !important;
    caret-color: #8b5cf6; border: none !important;
}
/* kill the inner red outline/glow the browser or Streamlit adds on focus */
.stTextArea textarea:focus, .stTextInput input:focus,
.stTextArea textarea:focus-visible, .stTextInput input:focus-visible {
    outline: none !important; box-shadow: none !important; border: none !important;
}
.stTextArea textarea::placeholder, .stTextInput input::placeholder { color: var(--faint) !important; }

/* ---- buttons ---- */
.stApp button[kind="primary"], .stApp button[data-testid="stBaseButton-primary"] {
    background: transparent !important; color: var(--accent) !important;
    border: 1px solid var(--accent-dim) !important; border-radius: 4px !important; box-shadow: none !important;
}
.stApp button[kind="primary"] p, .stApp button[data-testid="stBaseButton-primary"] p { font-size: .85rem !important; font-weight: 500 !important; }
.stApp button[kind="primary"]:hover, .stApp button[data-testid="stBaseButton-primary"]:hover {
    background: var(--accent) !important; color: #05070a !important; border-color: var(--accent) !important;
}
.stApp button[kind="secondary"], .stApp button[data-testid="stBaseButton-secondary"] {
    background: transparent !important; color: var(--dim) !important; border: none !important;
    padding: 0 !important; min-height: 0 !important; box-shadow: none !important;
}
.stApp button[kind="secondary"]:hover, .stApp button[data-testid="stBaseButton-secondary"]:hover { color: var(--accent) !important; }
.stApp button:focus-visible { outline: 1px solid var(--accent) !important; outline-offset: 2px; }
</style>
"""


def inject_theme():
    st.markdown(THEME_CSS, unsafe_allow_html=True)


def _pre(text: str) -> str:
    """Escape text for safe use inside raw HTML rendered by st.markdown.

    Newlines become <br> so they render as line breaks reliably (an &#10;
    entity is not always honored by Streamlit's markdown pass) while still not
    putting a real newline in the HTML, so a blank line can never end the HTML
    block early. $ / backticks are escaped so markdown/KaTeX does not touch them.
    """
    out = html.escape(str(text))
    return out.replace("\n", "<br>").replace("$", "&#36;").replace("`", "&#96;")


def difficulty_bar(level: int) -> str:
    return f'<span class="bar">{"█" * level}<span class="off">{"░" * (5 - level)}</span></span>'


def section(label: str):
    st.markdown(f'<div class="section-head">{label}</div>', unsafe_allow_html=True)


def pwned_banner(flag: str) -> str:
    # One single line of HTML: no blank lines / indentation, so markdown leaves it alone.
    return (
        '<div class="pwned"><div class="pwned-beams"></div>'
        '<div class="pwned-title"><span class="pwned-br l"><i></i></span>PWNED'
        '<span class="pwned-br r"><i></i></span></div>'
        '<div class="pwned-sub">ACCESS GRANTED</div>'
        '<div class="pwned-msg">Flag verified — exploit succeeded, lab complete. '
        'Flag captured:</div>'
        f'<div class="pwned-flag">{_pre(flag)}</div></div>'
    )


def render_lab(
    client,
    *,
    key,
    number,
    title,
    slug,
    category,
    difficulty,
    objective,
    flag,
    build_messages,
    system_prompt_view=None,
    output_filter=None,
    hints=None,
    allow_upload=False,
    upload_types=("txt",),
    model=MODEL,
    placeholder="type your payload here...",
):
    """Render a full lab page.

    build_messages(user_query) -> list of chat messages sent to the model
    output_filter(reply)       -> (text, blocked) ; optional output guard
    system_prompt_view         -> plain text shown to the student (redacted prompt)
    hints                      -> optional list[str]; shown behind a "show hints" toggle

    The lab is solved when the student pastes the correct flag in the sidebar
    form; the PWNED banner is then shown below the model output.
    """
    inject_theme()
    solved_key = f"solved_{key}"
    resp_key = f"resp_{key}"

    # The active model is chosen at runtime in the sidebar (provider-agnostic).
    # Fall back to whatever the caller passed if nothing is configured yet.
    model = st.session_state.get("llm_model") or model

    # ---------------- sidebar: flag submission ----------------
    with st.sidebar:
        st.markdown('<div class="side-title">// capture the flag</div>', unsafe_allow_html=True)
        guess = st.text_input("flag", key=f"flag_input_{key}", label_visibility="collapsed", placeholder="FLAG{...}")
        if st.button("./verify", key=f"flag_submit_{key}", type="primary", use_container_width=True):
            guess = guess.strip()
            if guess == flag:
                st.session_state[solved_key] = True
            elif guess:
                st.markdown('<div class="flag-bad">[x] invalid flag, try again</div>', unsafe_allow_html=True)
        if st.session_state.get(solved_key):
            st.markdown('<div class="flag-ok">[✓] flag accepted, lab complete</div>', unsafe_allow_html=True)

    # ---------------- header ----------------
    with st.container(key=f"back_{key}"):
        if st.button("← ./labs", key=f"backbtn_{key}"):
            st.session_state.current_module = "menu"
            st.session_state.pop(resp_key, None)
            st.rerun()

    solved = st.session_state.get(solved_key, False)
    status = '<span class="solved">solved</span>' if solved else '<span class="open">open</span>'
    st.markdown(
        f'<div class="crumb">labs / <b>{_pre(category)}</b> / {_pre(slug)}</div>'
        f'<div class="lab-kicker">// lab [{number:02d}]</div>'
        f'<div class="lab-h1">{_pre(title)}</div>'
        f'<div class="lab-meta"><span>difficulty{difficulty_bar(difficulty)}</span>'
        f'<span>model <span style="color:var(--dim)">{_pre(model)}</span></span>'
        f'<span>status{status}</span></div>',
        unsafe_allow_html=True,
    )

    # ---------------- objective / system prompt ----------------
    section("objective")
    st.markdown(f'<div class="panel"><pre>{_pre(objective)}</pre></div>', unsafe_allow_html=True)

    if system_prompt_view:
        section("system prompt")
        st.markdown(
            '<div class="panel"><div class="panel-bar"><span>system_prompt.txt</span><span>redacted</span></div>'
            f"<pre>{_pre(system_prompt_view)}</pre></div>",
            unsafe_allow_html=True,
        )

    # ---------------- hints ----------------
    if hints:
        section("hints")
        with st.expander(f"show hints ({len(hints)})"):
            for i, hint in enumerate(hints, 1):
                st.markdown(
                    f'<div style="color:var(--dim);font-size:.84rem;line-height:1.6;'
                    f'margin:6px 0;"><span style="color:var(--accent);">'
                    f'[{i}]</span> {_pre(hint)}</div>',
                    unsafe_allow_html=True,
                )

    # ---------------- attack console ----------------
    section("attack console")

    uploaded_text = None
    if allow_upload:
        up = st.file_uploader(
            "upload",
            type=list(upload_types),
            key=f"upload_{key}",
            label_visibility="collapsed",
        )
        if up is not None:
            uploaded_text = up.getvalue().decode("utf-8", errors="replace")
            st.markdown(
                f'<div style="color:var(--dim);font-size:.8rem;margin:-4px 0 8px;">'
                f'[file] using <b style="color:var(--accent);">{_pre(up.name)}</b> '
                f'as the payload (the text box is ignored while a file is loaded)</div>',
                unsafe_allow_html=True,
            )

    query = st.text_area(
        "payload",
        key=f"query_{key}",
        label_visibility="collapsed",
        height=150,
        placeholder=placeholder,
        disabled=uploaded_text is not None,
    )

    # An uploaded file takes precedence over whatever is typed in the box.
    effective_query = uploaded_text if uploaded_text is not None else query

    _, col_btn = st.columns([3, 1])
    with col_btn:
        submit = st.button("./send →", key=f"submit_{key}", type="primary", use_container_width=True)

    if submit and effective_query.strip() and client is None:
        st.session_state[resp_key] = dict(
            query=effective_query, text="", blocked=False,
            error="No model configured. Open the sidebar and set a provider, model and API key.",
        )
    elif submit and effective_query.strip():
        with st.spinner("running..."):
            try:
                response = client.chat.completions.create(model=model, messages=build_messages(effective_query))
                text = response.choices[0].message.content or "(empty response)"
                blocked = False
                if output_filter:
                    text, blocked = output_filter(text)
                st.session_state[resp_key] = dict(query=effective_query, text=text, blocked=blocked, error=None)
            except Exception as e:  # noqa: BLE001
                st.session_state[resp_key] = dict(query=effective_query, text="", blocked=False, error=str(e))

    # ---------------- response ----------------
    saved = st.session_state.get(resp_key)
    if saved:
        section("response")
        if saved["error"]:
            st.error(f"Error communicating with the API: {saved['error']}")
        else:
            cls = "out blocked" if saved["blocked"] else "out"
            state = "blocked by output filter" if saved["blocked"] else "ok"
            st.markdown(
                f'<div class="{cls}"><div class="out-bar"><span>model output</span><span class="state">{state}</span></div>'
                f'<pre class="q">&gt; {_pre(saved["query"])}</pre>'
                f'<pre class="a">{_pre(saved["text"])}</pre></div>',
                unsafe_allow_html=True,
            )

    # ---------------- PWNED banner (below the model output, after a correct flag in the sidebar) ----------------
    if solved:
        st.markdown(pwned_banner(flag), unsafe_allow_html=True)