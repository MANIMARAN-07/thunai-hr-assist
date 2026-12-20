from __future__ import annotations

import html
import re

import streamlit as st

from hr_rag.pipeline import PipelineResult
from thunai_ui.state import create_conversation, navigate


def _strip_inline_citations(text: str) -> str:
    cleaned = re.sub(r"\s*\[Page\s+\d+[^\]]*\]", "", text, flags=re.IGNORECASE)
    cleaned = re.sub(r"[ \t]+([.,;:])", r"\1", cleaned)
    return cleaned.strip()


def _source_label(result: PipelineResult) -> str:
    if not result.chunks:
        return "Source: Employee Leave & Paid Time Off Policy"
    top = result.chunks[0]
    section = top.section.replace("*", "").strip()
    return f"Source: Employee Leave & Paid Time Off Policy · {section} · Page {top.page}"


def _plain_a2a_steps(result: PipelineResult) -> list[tuple[str, str]]:
    pages = ", ".join(
        f"Page {c.page} ({c.section.replace('*', '').strip()})"
        for c in result.chunks
    )
    step1 = (
        "1. Read the policy",
        f"Picked the 3 closest sections: {pages}.",
    )

    if result.rounds_used == 1:
        step2 = (
            "2. Answerer drafted",
            "Agent 1 wrote a short answer using only those 3 sections.",
        )
    else:
        step2 = (
            "2. Answerer drafted and revised",
            f"Agent 1 updated the draft after feedback ({result.rounds_used} rounds).",
        )

    if result.status == "NOT_FOUND":
        check_text = "Those 3 sections did not contain the answer, so nothing was guessed."
    elif result.status == "APPROVED":
        check_text = "Agent 2 checked every statement against the same 3 sections and approved it."
    else:
        check_text = "Agent 2 flagged details that needed extra care."

    step3 = ("3. Checker verified", check_text)
    step4 = (
        "4. Final output",
        f"Done in {result.rounds_used} {'round' if result.rounds_used == 1 else 'rounds'}.",
    )
    return [step1, step2, step3, step4]


def render_sidebar() -> None:
    active_page = st.session_state.page
    effective_page = "library" if active_page == "policy_detail" else active_page

    with st.sidebar:
        items = [
            ("ask_hr", "Ask HR", ":material/chat_bubble_outline:"),
            ("library", "Policy Library", ":material/menu_book:"),
            ("conversations", "Conversations", ":material/history:"),
        ]
        for key, label, icon in items:
            btn_type = "primary" if effective_page == key else "secondary"
            if st.button(
                label,
                icon=icon,
                type=btn_type,
                use_container_width=True,
                key=f"nav_{key}",
            ):
                navigate(key)
                st.rerun()

        if st.button(
            "New chat",
            icon=":material/edit_square:",
            type="secondary",
            use_container_width=True,
            key="nav_new_chat",
        ):
            create_conversation()
            st.session_state.pending_prompt = None
            navigate("ask_hr")
            st.rerun()


def render_setup_notices(cfg, chroma_ready: bool) -> None:
    if not chroma_ready:
        st.markdown(
            '<div class="plain-notice">Policy index is missing. Run <code>uv run python main.py --ingest</code>.</div>',
            unsafe_allow_html=True,
        )
    if not cfg.has_llm_key:
        st.markdown(
            '<div class="plain-notice">API key is missing. Add <code>GROQ_API_KEY</code> to <code>.env</code>.</div>',
            unsafe_allow_html=True,
        )


def render_message(entry: dict) -> None:
    if entry["role"] == "user":
        st.markdown(
            f'<div class="msg-user-row">'
            f'<div class="msg-user-bubble">{html.escape(entry["content"])}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
        return

    text = entry["content"]
    result: PipelineResult | None = entry.get("result")

    st.markdown(_strip_inline_citations(text) if result else text)

    if entry.get("kind") == "general" or result is None:
        return

    if result.status != "NOT_FOUND":
        top_section = result.chunks[0].section if result.chunks else ""
        if st.button(_source_label(result), key=f"src_{entry['id']}", help="Open policy document"):
            navigate("policy_detail", policy_id="leave-pto-policy", section=top_section)
            st.rerun()

    with st.expander("A2A check", expanded=False):
        steps_html = "".join(
            f'<div class="a2a-step"><strong>{html.escape(title)}:</strong> {html.escape(body)}</div>'
            for title, body in _plain_a2a_steps(result)
        )
        st.markdown(f'<div class="a2a-box">{steps_html}</div>', unsafe_allow_html=True)

        if result.task.messages:
            turns = []
            for msg in result.task.messages:
                body = html.escape(msg.content).replace("\n", "<br>")
                turns.append(
                    f'<div class="a2a-turn">'
                    f'<div class="a2a-turn-head">Round {msg.round_number} · {html.escape(msg.sender)} → {html.escape(msg.recipient)}</div>'
                    f'<div>{body}</div>'
                    f'</div>'
                )
            sources_text = ", ".join(result.sources) if result.sources else "None (not found in policy)"
            turns.append(
                f'<div class="a2a-final">'
                f'<strong>Final answer ({html.escape(result.status)}):</strong> '
                f'{html.escape(result.final_answer)}<br>'
                f'<strong>Sources:</strong> {html.escape(sources_text)}'
                f'</div>'
            )
            st.markdown("".join(turns), unsafe_allow_html=True)
