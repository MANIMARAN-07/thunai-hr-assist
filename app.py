from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from hr_rag.config import get_settings
from hr_rag.vector_store import ingest_policy
from thunai_ui.components import render_sidebar
from thunai_ui.policies import load_policy_catalog
from thunai_ui.screens import (
    render_ask_hr,
    render_conversations,
    render_policy_detail,
    render_policy_library,
)
from thunai_ui.state import init_state
from thunai_ui.tokens import build_css


@st.cache_resource(show_spinner="Preparing HR policy index...")
def _ensure_policy_index(_chroma_dir_str: str) -> bool:
    cfg = get_settings()
    if cfg.chroma_dir.exists() and any(cfg.chroma_dir.iterdir()):
        return True
    try:
        ingest_policy(cfg, reset=True)
        return cfg.chroma_dir.exists()
    except Exception:
        return False


def main() -> None:
    st.set_page_config(
        page_title="Thunai-HR Assist",
        page_icon="○",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    init_state()
    st.markdown(build_css(), unsafe_allow_html=True)

    cfg = get_settings()
    chroma_ready = _ensure_policy_index(str(cfg.chroma_dir))
    catalog = load_policy_catalog(cfg.policy_path)

    render_sidebar()

    page = st.session_state.page
    if page == "ask_hr":
        render_ask_hr(cfg, chroma_ready)
    elif page == "library":
        render_policy_library(cfg, chroma_ready, catalog)
    elif page == "policy_detail":
        render_policy_detail(cfg, chroma_ready, catalog)
    elif page == "conversations":
        render_conversations(cfg, chroma_ready)
    else:
        render_ask_hr(cfg, chroma_ready)


if __name__ == "__main__":
    main()
