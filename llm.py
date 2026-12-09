"""Provider-agnostic LLM configuration for the labs.

Every lab calls `client.chat.completions.create(model=..., messages=...)`,
which is the OpenAI SDK shape. By using the OpenAI SDK with a configurable
`base_url`, the labs work with ANY OpenAI-compatible provider: OpenAI, Groq,
OpenRouter, Together, Fireworks, and local runtimes such as Ollama or
LM Studio.

The user picks provider / base_url / API key / model from the sidebar at
runtime, so nothing is hard-coded and the key stays on their own machine.
Values fall back to environment variables (see .env.example).
"""
import os

import streamlit as st

try:
    from openai import OpenAI
except ImportError:  # the package is listed in requirements.txt
    OpenAI = None


# name -> (base_url, needs_api_key, example_model)
PROVIDERS = {
    "Groq":              ("https://api.groq.com/openai/v1", True,  "openai/gpt-oss-20b"),
    "OpenAI":            ("https://api.openai.com/v1",      True,  "gpt-4o-mini"),
    "OpenRouter":        ("https://openrouter.ai/api/v1",   True,  "meta-llama/llama-3.1-8b-instruct"),
    "Together":          ("https://api.together.xyz/v1",    True,  "meta-llama/Llama-3.3-70B-Instruct-Turbo"),
    "Ollama (local)":    ("http://localhost:11434/v1",      False, "llama3.1"),
    "LM Studio (local)": ("http://localhost:1234/v1",       False, "local-model"),
    "Custom":            ("",                               True,  ""),
}

_DEFAULT_PROVIDER = os.environ.get("LLM_PROVIDER", "Groq")


def _init_state():
    ss = st.session_state
    if "llm_provider" not in ss:
        ss.llm_provider = _DEFAULT_PROVIDER if _DEFAULT_PROVIDER in PROVIDERS else "Groq"
    base, _needs, model = PROVIDERS.get(ss.llm_provider, PROVIDERS["Groq"])
    ss.setdefault("llm_base_url", os.environ.get("LLM_BASE_URL", base))
    # SECURITY: never seed the API-key widget from the environment. A hosted
    # demo may set LLM_API_KEY / GROQ_API_KEY as an env var; we use that inside
    # build_client, but it must NOT appear in the visible (reveal-able) field,
    # or any visitor could click the eye icon and read the owner's key.
    ss.setdefault("llm_api_key", "")
    ss.setdefault("llm_model", os.environ.get("LLM_MODEL", model))


def _env_key() -> str:
    return os.environ.get("LLM_API_KEY") or os.environ.get("GROQ_API_KEY") or ""


def has_env_key() -> bool:
    return bool(_env_key())


def _effective_key() -> str:
    # A key typed in the sidebar wins; otherwise fall back to a hosted env key.
    return st.session_state.get("llm_api_key") or _env_key()


def is_configured() -> bool:
    ss = st.session_state
    _, needs_key, _ = PROVIDERS.get(ss.get("llm_provider", "Groq"), ("", True, ""))
    has_key = bool(_effective_key()) or not needs_key
    return bool(ss.get("llm_base_url") and ss.get("llm_model") and has_key)


def get_model():
    return st.session_state.get("llm_model")


def build_client():
    """Return (client, error). client is None if not ready / misconfigured."""
    if OpenAI is None:
        return None, "The 'openai' package is not installed (pip install -r requirements.txt)."
    if not is_configured():
        return None, "Model not configured."
    ss = st.session_state
    key = _effective_key() or "not-needed"  # local providers accept any string
    try:
        return OpenAI(base_url=ss["llm_base_url"], api_key=key), None
    except Exception as e:  # noqa: BLE001
        return None, str(e)


def render_settings_sidebar():
    """Render the provider/model settings in the sidebar. Inline-styled so it
    looks right on every page (menu or lab), independent of the lab theme."""
    _init_state()
    ss = st.session_state

    with st.sidebar:
        st.markdown(
            '<div style="color:#3ddc97;font-size:.8rem;margin:10px 0 10px;">'
            '// model settings</div>',
            unsafe_allow_html=True,
        )

        names = list(PROVIDERS.keys())
        provider = st.selectbox(
            "provider", names, index=names.index(ss.llm_provider),
        )
        if provider != ss.llm_provider:
            # Switching provider pre-fills its base_url and example model.
            ss.llm_provider = provider
            base, _needs, model = PROVIDERS[provider]
            ss.llm_base_url = base
            if model:
                ss.llm_model = model
            st.rerun()

        ss.llm_base_url = st.text_input("base url", value=ss.llm_base_url)
        ss.llm_model = st.text_input("model", value=ss.llm_model)
        key_help = "Leave empty for local providers (Ollama / LM Studio)."
        if has_env_key():
            key_help = ("A hosted demo key is active for this site. Leave this "
                        "empty to use it, or enter your own to use your model.")
        ss.llm_api_key = st.text_input(
            "api key", value=ss.llm_api_key, type="password", help=key_help,
        )

        if is_configured():
            using_own = bool(ss.get("llm_api_key"))
            note = "model configured" if using_own else (
                "using the site's demo key" if has_env_key() else "model configured"
            )
            st.markdown(
                f'<div style="color:#3ddc97;font-size:.8rem;margin-top:10px;">'
                f'[✓] {note}</div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<div style="color:#ff5c6c;font-size:.8rem;margin-top:10px;">'
                '[!] set base url, model and api key</div>',
                unsafe_allow_html=True,
            )
        st.markdown(
            '<hr style="border:none;border-top:1px solid #1a232e;margin:14px 0;">',
            unsafe_allow_html=True,
        )
