from __future__ import annotations

import html
import re
import uuid

import streamlit as st
from langchain_core.messages import HumanMessage, SystemMessage

from thunai_ui.components import render_message, render_setup_notices
from thunai_ui.policies import PolicyDocument, find_policy
from thunai_ui.state import active_conversation, create_conversation, navigate, today_label
from hr_rag.llm import MissingAPIKeyError, get_llm
from hr_rag.pipeline import PolicyRAGPipeline

HR_KEYWORDS = (
    "leave", "leaves", "pto", "holiday", "holidays", "sick", "casual", "annual",
    "maternity", "paternity", "marriage", "comp off", "comp-off", "carry forward",
    "encash", "encashment", "probation", "notice period", "intern", "interns",
    "hrms", "hr ", "policy", "policies", "attendance", "work from home", "wfh",
    "reimburse", "reimbursement", "salary", "payroll", "benefit", "benefits",
    "gym", "internet", "insurance", "stipend", "allowance", "bonus", "resign",
    "termination", "office", "working hours", "travel", "expense", "wednesday",
)

LEAVE_REQUEST_RE = re.compile(
    r"\b(want|need|apply|take|request|book)\b.{0,25}\bleave\b|\bleave\b.{0,20}\b(from|on|between)\b",
    re.IGNORECASE,
)


def _quick_greeting(text: str) -> str | None:
    cleaned = re.sub(r"[^a-z0-9\s]", "", text.lower()).strip()
    if cleaned in {"hi", "hii", "hiii", "hello", "hey", "heyy", "yo", "namaste", "good morning", "good afternoon", "good evening"}:
        return "Hello. How can I help you with your HR policies?"
    if cleaned in {"thanks", "thank you", "thx", "ty", "ok", "okay", "cool", "nice"}:
        return "You are welcome. Let me know if you have another question."
    if cleaned in {"bye", "goodbye", "see you", "cya"}:
        return "Goodbye."
    return None


def _is_hr_question(text: str) -> bool:
    padded = f" {text.lower().strip()} "
    return bool(LEAVE_REQUEST_RE.search(text)) or any(kw in padded for kw in HR_KEYWORDS)


def _answer_general_llm(question: str, cfg, context: str) -> str:
    llm, _ = get_llm(role="answerer", settings=cfg, temperature=0.0)
    parts = [f"Question: {question}"]
    if context and context != "(No prior conversation.)":
        parts.insert(0, f"Earlier chat:\n{context}")
    messages = [
        SystemMessage(
            content=(
                "You are Thunai-HR Assist, a helpful, calm assistant. "
                "Answer this general question clearly and concisely in 1 to 4 plain sentences. "
                "Never invent company-specific HR policies or rules."
            )
        ),
        HumanMessage(content="\n\n".join(parts)),
    ]
    response = llm.invoke(messages)
    content = getattr(response, "content", response)
    return str(content).strip()


def _show_step(slot, message: str) -> None:
    slot.markdown(
        f'<div class="thinking-row"><span class="thinking-dot"></span><span>{html.escape(message)}</span></div>',
        unsafe_allow_html=True,
    )


def _run_reply(question: str, cfg, chat: dict) -> None:
    quick = _quick_greeting(question)
    if quick is not None:
        chat["messages"].append(
            {
                "id": uuid.uuid4().hex[:8],
                "role": "assistant",
                "kind": "general",
                "content": quick,
                "result": None,
            }
        )
        return

    context = chat["memory"].recent_summary()
    if st.session_state.attached_context:
        context = (context + "\n\nAttached note:\n" + st.session_state.attached_context[:1500]).strip()
        st.session_state.attached_context = None

    slot = st.empty()
    _show_step(slot, "Thinking...")
    try:
        if not _is_hr_question(question):
            _show_step(slot, "Writing a helpful answer...")
            reply = _answer_general_llm(question, cfg, context)
            chat["memory"].add_user(question)
            chat["memory"].add_ai(reply)
            chat["messages"].append(
                {
                    "id": uuid.uuid4().hex[:8],
                    "role": "assistant",
                    "kind": "general",
                    "content": reply,
                    "result": None,
                }
            )
            return

        query_for_rag = question
        if LEAVE_REQUEST_RE.search(question):
            query_for_rag = (
                f"{question}\n"
                "Explain clearly how to apply for these leave dates using only the policy rules "
                "(HRMS submission, notice period, manager approval, HR email, and whether any date matches a listed holiday)."
            )

        pipeline = PolicyRAGPipeline(settings=cfg)
        result = pipeline.ask(
            query_for_rag,
            conversation_context=context,
            on_progress=lambda step: _show_step(slot, step),
        )
        chat["memory"].add_user(question)
        chat["memory"].add_ai(result.final_answer)
        chat["messages"].append(
            {
                "id": uuid.uuid4().hex[:8],
                "role": "assistant",
                "kind": "policy",
                "content": result.final_answer,
                "result": result,
            }
        )
    except (MissingAPIKeyError, FileNotFoundError) as exc:
        chat["messages"].append(
            {
                "id": uuid.uuid4().hex[:8],
                "role": "assistant",
                "kind": "general",
                "content": str(exc),
                "result": None,
            }
        )
    except Exception as exc:
        chat["messages"].append(
            {
                "id": uuid.uuid4().hex[:8],
                "role": "assistant",
                "kind": "general",
                "content": f"Something went wrong: {exc}",
                "result": None,
            }
        )
    finally:
        slot.empty()


def render_ask_hr(cfg, chroma_ready: bool) -> None:
    chat = active_conversation()
    pending = st.session_state.pending_prompt
    st.session_state.pending_prompt = None

    if pending:
        if not chat["messages"]:
            chat["title"] = pending.strip()[:48]
            chat["date"] = today_label()
        chat["messages"].append(
            {
                "id": uuid.uuid4().hex[:8],
                "role": "user",
                "content": pending,
                "result": None,
            }
        )

    if not chat["messages"]:
        st.markdown(
            '<div class="hero-wrap">'
            '<div class="hero-title">A simple HR policy assistant.</div>'
            '<p class="hero-sub">Find clarity in your organization\'s HR policies.</p>'
            '</div>',
            unsafe_allow_html=True,
        )
        render_setup_notices(cfg, chroma_ready)
    else:
        for entry in chat["messages"]:
            render_message(entry)

        if pending:
            _run_reply(pending, cfg, chat)
            st.rerun()

        render_setup_notices(cfg, chroma_ready)

    submitted = st.chat_input(
        "Ask anything about your HR policies...",
        accept_file=True,
        file_type=["md", "txt"],
    )
    if submitted is not None:
        text = submitted.strip() if isinstance(submitted, str) else (getattr(submitted, "text", "") or "").strip()
        files = [] if isinstance(submitted, str) else list(getattr(submitted, "files", None) or [])
        if files:
            try:
                st.session_state.attached_context = files[0].getvalue().decode("utf-8", errors="ignore")
            except Exception:
                pass
        if text:
            st.session_state.pending_prompt = text
            st.rerun()


def render_policy_library(cfg, chroma_ready: bool, catalog: list[PolicyDocument]) -> None:
    st.markdown(
        '<h1 class="page-title">Policy Library</h1>'
        '<p class="page-sub">Your organization\'s policies, organized in one place.</p>',
        unsafe_allow_html=True,
    )

    for doc in catalog:
        left, right = st.columns([5.2, 1.0])
        with left:
            st.markdown(
                f'<div class="doc-row">'
                f'<div class="doc-title">{html.escape(doc.title)}</div>'
                f'<div class="doc-summary">{html.escape(doc.summary)}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )
        with right:
            st.markdown('<div style="height:14px;"></div>', unsafe_allow_html=True)
            if st.button("Open", key=f"open_pol_{doc.id}", use_container_width=True):
                navigate("policy_detail", policy_id=doc.id)
                st.rerun()

    st.markdown('<hr class="sidebar-line">', unsafe_allow_html=True)


def render_policy_detail(cfg, chroma_ready: bool, catalog: list[PolicyDocument]) -> None:
    doc = find_policy(catalog, st.session_state.selected_policy_id)
    if doc is None:
        st.markdown('<div class="plain-empty">Policy document not found.</div>', unsafe_allow_html=True)
        return

    back_target = st.session_state.prev_page if st.session_state.prev_page in ("library", "ask_hr") else "library"
    back_label = "← Back to Policy Library" if back_target == "library" else "← Back to Ask HR"

    if st.button(back_label, key="back_policy"):
        navigate(back_target)
        st.rerun()

    st.markdown(
        f'<h1 class="page-title" style="margin-top:8px;">{html.escape(doc.title)}</h1>',
        unsafe_allow_html=True,
    )

    if st.session_state.selected_section:
        st.markdown(
            f'<div class="plain-notice">Source section: <strong>{html.escape(st.session_state.selected_section)}</strong></div>',
            unsafe_allow_html=True,
        )

    if doc.toc:
        toc_lines = "<br>".join(f"· {html.escape(sec)}" for sec in doc.toc)
        st.markdown(f'<div class="toc-box">{toc_lines}</div>', unsafe_allow_html=True)

    with st.container(border=True):
        st.markdown(doc.content_md)


def render_conversations(cfg, chroma_ready: bool) -> None:
    st.markdown(
        '<h1 class="page-title">Conversations</h1>'
        '<p class="page-sub">Previous questions and answers.</p>',
        unsafe_allow_html=True,
    )

    items = [
        chat
        for chat in reversed(list(st.session_state.conversations.values()))
        if chat["messages"]
    ]
    if not items:
        st.markdown('<div class="plain-empty">No conversations yet.</div>', unsafe_allow_html=True)
        return

    for chat in items:
        preview = chat["messages"][-1]["content"].replace("\n", " ").strip()
        if len(preview) > 110:
            preview = preview[:107].rstrip() + "…"

        c_main, c_open, c_del = st.columns([4.5, 0.9, 0.7])
        with c_main:
            st.markdown(
                f'<div class="doc-row">'
                f'<div class="doc-title">{html.escape(chat["title"])}</div>'
                f'<div class="doc-summary">{html.escape(chat["date"])} · {html.escape(preview)}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )
        with c_open:
            st.markdown('<div style="height:12px;"></div>', unsafe_allow_html=True)
            if st.button("Open", key=f"open_chat_{chat['id']}", use_container_width=True):
                st.session_state.active_chat_id = chat["id"]
                navigate("ask_hr")
                st.rerun()
        with c_del:
            st.markdown('<div style="height:12px;"></div>', unsafe_allow_html=True)
            if st.button("", icon=":material/delete_outline:", key=f"del_chat_{chat['id']}", help="Delete"):
                cid = chat["id"]
                del st.session_state.conversations[cid]
                if st.session_state.active_chat_id == cid:
                    create_conversation()
                st.rerun()

    st.markdown('<hr class="sidebar-line">', unsafe_allow_html=True)
