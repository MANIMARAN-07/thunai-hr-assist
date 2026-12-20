from __future__ import annotations

import uuid
from datetime import datetime

import streamlit as st

from hr_rag.memory import PolicyConversationMemory


def today_label() -> str:
    return datetime.now().strftime("%d %B").lstrip("0")


def init_state() -> None:
    if "page" not in st.session_state:
        st.session_state.page = "ask_hr"
    if "prev_page" not in st.session_state:
        st.session_state.prev_page = "library"
    if "selected_policy_id" not in st.session_state:
        st.session_state.selected_policy_id = "leave-pto-policy"
    if "selected_section" not in st.session_state:
        st.session_state.selected_section = ""
    if "conversations" not in st.session_state:
        st.session_state.conversations = {}
    if "active_chat_id" not in st.session_state or st.session_state.active_chat_id not in st.session_state.conversations:
        create_conversation()
    if "feedback" not in st.session_state:
        st.session_state.feedback = {}
    if "pending_prompt" not in st.session_state:
        st.session_state.pending_prompt = None
    if "attached_context" not in st.session_state:
        st.session_state.attached_context = None


def create_conversation() -> str:
    cid = uuid.uuid4().hex[:8]
    st.session_state.conversations[cid] = {
        "id": cid,
        "title": "New conversation",
        "date": today_label(),
        "messages": [],
        "memory": PolicyConversationMemory(),
    }
    st.session_state.active_chat_id = cid
    return cid


def active_conversation() -> dict:
    cid = st.session_state.active_chat_id
    if cid not in st.session_state.conversations:
        create_conversation()
    return st.session_state.conversations[st.session_state.active_chat_id]


def navigate(page: str, *, policy_id: str | None = None, section: str = "") -> None:
    if page == "policy_detail" and st.session_state.page != "policy_detail":
        st.session_state.prev_page = st.session_state.page
    st.session_state.page = page
    if policy_id:
        st.session_state.selected_policy_id = policy_id
    st.session_state.selected_section = section
