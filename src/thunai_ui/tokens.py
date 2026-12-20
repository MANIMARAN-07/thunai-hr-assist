from __future__ import annotations

PALETTE = {
    "bg": "#F8F7F3",
    "text": "#242621",
    "muted": "#63645D",
    "accent": "#687B68",
    "border": "#E9E7E0",
    "card": "#FFFFFF",
    "subtle": "#F0EFE9",
}


def build_css() -> str:
    return f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600;1,6..72,400&display=swap');

:root {{
    --bg: {PALETTE["bg"]};
    --text: {PALETTE["text"]};
    --muted: {PALETTE["muted"]};
    --accent: {PALETTE["accent"]};
    --border: {PALETTE["border"]};
    --card: {PALETTE["card"]};
    --subtle: {PALETTE["subtle"]};
    --font: 'Newsreader', Georgia, 'Times New Roman', serif;
}}

html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"], [data-testid="stBottom"], [data-testid="stBottom"] > div, button, input, textarea, select {{
    background-color: var(--bg);
    color: var(--text);
    font-family: var(--font) !important;
    -webkit-font-smoothing: antialiased;
}}

[data-testid="stDecoration"],
[data-testid="stStatusWidget"],
[data-testid="stAppDeployButton"],
[data-testid="stMainMenu"],
[data-testid="stToolbarActions"],
[data-testid="stSidebarResizeHandle"],
.stDeployButton,
#MainMenu,
footer {{
    display: none !important;
    visibility: hidden !important;
    pointer-events: none !important;
}}

[data-testid="stHeader"] {{
    background: var(--bg) !important;
    border-bottom: none !important;
    height: 3rem !important;
}}

[data-testid="stToolbar"] {{
    background: transparent !important;
}}

[data-testid="stExpandSidebarButton"],
[data-testid="stSidebarCollapseButton"] {{
    display: inline-flex !important;
    visibility: visible !important;
    opacity: 1 !important;
    z-index: 9999 !important;
}}

[data-testid="stExpandSidebarButton"] button,
[data-testid="stSidebarCollapseButton"] button,
[data-testid="stHeader"] button {{
    color: var(--text) !important;
    background: transparent !important;
    border: 1px solid transparent !important;
    border-radius: 6px !important;
}}

[data-testid="stExpandSidebarButton"] button:hover,
[data-testid="stSidebarCollapseButton"] button:hover,
[data-testid="stHeader"] button:hover {{
    background: var(--subtle) !important;
    border-color: var(--border) !important;
}}

[data-testid="stSidebar"] {{
    background-color: var(--card) !important;
    border-right: 1px solid var(--border) !important;
    resize: none !important;
    position: relative !important;
}}

[data-testid="stSidebar"][aria-expanded="true"] {{
    min-width: 224px !important;
    max-width: 224px !important;
    width: 224px !important;
    height: 100vh !important;
}}

[data-testid="stSidebar"][aria-expanded="false"] {{
    min-width: 0 !important;
    max-width: 0 !important;
    width: 0 !important;
    border-right: none !important;
    overflow: hidden !important;
}}

[data-testid="stSidebar"] > div:first-child {{
    background-color: var(--card) !important;
    height: 100vh !important;
    padding: 0 !important;
}}

[data-testid="stSidebarContent"] {{
    background-color: var(--card) !important;
    height: 100vh !important;
    position: relative !important;
    display: flex !important;
    flex-direction: column !important;
}}

[data-testid="stSidebarHeader"] {{
    display: flex !important;
    flex-direction: row !important;
    align-items: center !important;
    justify-content: space-between !important;
    padding: 0 0.45rem 0 0.85rem !important;
    margin: 0 0 0.45rem 0 !important;
    border-bottom: 1px solid var(--border) !important;
    height: 52px !important;
    min-height: 52px !important;
    gap: 6px !important;
}}

[data-testid="stSidebarHeader"]::before {{
    content: "Thunai-HR Assist";
    font-family: var(--font);
    font-size: 16px;
    font-weight: 500;
    line-height: 1;
    color: var(--text);
    white-space: nowrap;
    letter-spacing: 0.005em;
    flex: 1 1 auto;
    display: flex;
    align-items: center;
}}

[data-testid="stSidebarHeader"] [data-testid="stSidebarCollapseButton"] {{
    margin-left: 0 !important;
    flex-shrink: 0 !important;
    display: inline-flex !important;
    align-items: center !important;
}}

[data-testid="stSidebarHeader"] img,
[data-testid="stSidebarHeader"] a,
[data-testid="stLogoSpacer"] {{
    display: none !important;
}}

[data-testid="stSidebarUserContent"] {{
    padding: 0.35rem 0.65rem 4.75rem 0.65rem !important;
    flex: 1 1 auto !important;
}}

[data-testid="stSidebar"] .st-key-nav_new_chat,
[data-testid="stSidebar"] [class*="st-key-nav_new_chat"] {{
    margin-top: 8px !important;
    padding-top: 8px !important;
    border-top: 1px solid var(--border) !important;
}}

.sidebar-line {{
    border: none;
    border-top: 1px solid var(--border);
    margin: 10px 4px;
}}

[data-testid="stSidebar"] .stButton > button {{
    background: transparent !important;
    color: var(--muted) !important;
    border: 1px solid transparent !important;
    border-radius: 6px !important;
    justify-content: flex-start !important;
    text-align: left !important;
    font-family: var(--font) !important;
    font-size: 14.5px !important;
    font-weight: 400 !important;
    padding: 0.42rem 0.6rem !important;
    min-height: 36px !important;
    box-shadow: none !important;
}}

[data-testid="stSidebar"] .stButton > button:hover {{
    background: var(--subtle) !important;
    color: var(--text) !important;
}}

[data-testid="stSidebar"] .stButton > button[kind="primary"] {{
    background: var(--subtle) !important;
    color: var(--text) !important;
    font-weight: 500 !important;
    border-left: 2px solid var(--accent) !important;
    border-radius: 0 6px 6px 0 !important;
}}

.block-container {{
    max-width: 780px !important;
    padding-top: 1.25rem !important;
    padding-bottom: 6rem !important;
    padding-left: 1.5rem !important;
    padding-right: 1.5rem !important;
}}

.hero-wrap {{
    padding: 20vh 0 28px 0;
    text-align: center;
}}

.hero-title {{
    font-family: var(--font);
    font-size: 38px;
    font-weight: 400;
    line-height: 1.2;
    letter-spacing: -0.02em;
    color: var(--text);
    margin: 0 0 10px 0;
}}

.hero-sub {{
    font-family: var(--font);
    font-size: 19px;
    color: var(--muted);
    margin: 0;
}}

.msg-user-row {{
    display: flex;
    justify-content: flex-end;
    margin: 20px 0 12px 0;
}}

.msg-user-bubble {{
    max-width: 78%;
    background: var(--subtle);
    color: var(--text);
    border-radius: 18px;
    padding: 10px 16px;
    font-family: var(--font);
    font-size: 16.5px;
    line-height: 1.5;
    white-space: pre-wrap;
    word-break: break-word;
}}

[data-testid="stMain"] [data-testid="stMarkdownContainer"] > p,
[data-testid="stMain"] [data-testid="stMarkdownContainer"] > ul li,
[data-testid="stMain"] [data-testid="stMarkdownContainer"] > ol li {{
    font-family: var(--font) !important;
    font-size: 17px !important;
    line-height: 1.68 !important;
    color: var(--text) !important;
}}

.thinking-row {{
    display: inline-flex;
    align-items: center;
    gap: 8px;
    color: var(--muted);
    font-family: var(--font);
    font-size: 15.5px;
    padding: 8px 0 14px 0;
}}

.thinking-dot {{
    width: 7px;
    height: 7px;
    border-radius: 999px;
    background: var(--accent);
    animation: pulseDot 1.1s ease-in-out infinite;
    flex-shrink: 0;
}}

@keyframes pulseDot {{
    0%, 100% {{ opacity: 0.25; transform: scale(0.85); }}
    50% {{ opacity: 1; transform: scale(1.1); }}
}}

div[class*="st-key-src_"] .stButton > button {{
    background: transparent !important;
    border: none !important;
    padding: 0 !important;
    min-height: 24px !important;
    color: var(--muted) !important;
    font-size: 13px !important;
    font-weight: 400 !important;
    justify-content: flex-start !important;
    text-align: left !important;
    box-shadow: none !important;
}}

div[class*="st-key-src_"] .stButton > button:hover {{
    color: var(--accent) !important;
    background: transparent !important;
    text-decoration: underline !important;
}}

[data-testid="stExpander"] {{
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    margin: 2px 0 18px 0 !important;
}}

[data-testid="stExpander"] details {{
    border: none !important;
    background: transparent !important;
}}

[data-testid="stExpander"] summary {{
    padding: 2px 0 !important;
    width: fit-content !important;
    border: none !important;
    background: transparent !important;
}}

[data-testid="stExpander"] summary p {{
    color: var(--muted) !important;
    font-family: var(--font) !important;
    font-size: 12.5px !important;
    font-weight: 400 !important;
}}

[data-testid="stExpander"] summary:hover p {{
    color: var(--text) !important;
}}

.a2a-box {{
    border-left: 2px solid var(--border);
    padding: 8px 14px;
    margin: 6px 0 10px 0;
    background: var(--card);
    border-radius: 0 6px 6px 0;
    font-size: 14.5px;
    line-height: 1.6;
    color: var(--text);
}}

.a2a-step {{
    margin-bottom: 8px;
}}

.a2a-step:last-child {{
    margin-bottom: 0;
}}

.a2a-turn {{
    border-left: 2px solid var(--border);
    padding: 6px 12px;
    margin: 8px 0;
    background: var(--card);
    font-size: 13.5px;
    line-height: 1.55;
    color: var(--text);
}}

.a2a-turn-head {{
    font-size: 11.5px;
    font-weight: 600;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    color: var(--muted);
    margin-bottom: 3px;
}}

.a2a-final {{
    border-top: 1px solid var(--border);
    margin-top: 10px;
    padding-top: 8px;
    font-size: 13.5px;
    line-height: 1.55;
    color: var(--text);
}}

.page-title {{
    font-family: var(--font);
    font-size: 32px;
    font-weight: 400;
    color: var(--text);
    margin: 0 0 4px 0;
}}

.page-sub {{
    font-size: 15px;
    color: var(--muted);
    margin: 0 0 20px 0;
}}

.doc-row {{
    padding: 14px 0 12px 0;
    border-top: 1px solid var(--border);
}}

.doc-title {{
    font-size: 18px;
    font-weight: 500;
    color: var(--text);
}}

.doc-summary {{
    font-size: 14px;
    color: var(--muted);
    margin-top: 3px;
    line-height: 1.45;
}}

.plain-notice {{
    border: 1px solid var(--border);
    border-radius: 8px;
    background: var(--card);
    padding: 10px 14px;
    font-size: 14px;
    color: var(--text);
    margin: 10px 0;
}}

.plain-empty {{
    border: 1px solid var(--border);
    border-radius: 8px;
    background: var(--card);
    padding: 28px 20px;
    text-align: center;
    color: var(--muted);
    font-size: 15.5px;
}}

.toc-box {{
    background: var(--subtle);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 12px 16px;
    margin: 10px 0 18px 0;
    font-size: 14.5px;
    line-height: 1.65;
}}

[data-testid="stVerticalBlockBorderWrapper"] {{
    background: var(--card) !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    padding: 20px 24px !important;
    box-shadow: none !important;
}}

[data-testid="stMain"] .stButton > button {{
    background: transparent !important;
    color: var(--text) !important;
    border: 1px solid var(--border) !important;
    border-radius: 6px !important;
    font-family: var(--font) !important;
    font-size: 14px !important;
    padding: 0.35rem 0.75rem !important;
    box-shadow: none !important;
}}

[data-testid="stMain"] .stButton > button:hover {{
    background: var(--subtle) !important;
    border-color: var(--text) !important;
}}

div[class*="st-key-back_"] .stButton > button {{
    border: none !important;
    padding: 0 !important;
    color: var(--muted) !important;
}}

[data-testid="stChatInput"] {{
    max-width: 740px !important;
    margin: 0 auto !important;
    background: transparent !important;
}}

[data-testid="stChatInput"] > div {{
    background: var(--card) !important;
    border: 1px solid var(--border) !important;
    border-radius: 22px !important;
    min-height: 44px !important;
    padding: 3px 8px 3px 14px !important;
    align-items: flex-end !important;
    box-shadow: none !important;
}}

[data-testid="stChatInput"] > div:focus-within {{
    border-color: var(--accent) !important;
}}

[data-testid="stChatInputTextArea"] {{
    background: var(--card) !important;
    color: var(--text) !important;
    font-family: var(--font) !important;
    font-size: 16px !important;
    line-height: 1.45 !important;
    padding-top: 6px !important;
    padding-bottom: 6px !important;
}}

[data-testid="stChatInputTextArea"]::placeholder {{
    color: var(--muted) !important;
}}

[data-testid="stChatInputSubmitButton"] {{
    background: var(--accent) !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 999px !important;
    width: 32px !important;
    height: 32px !important;
    margin-bottom: 3px !important;
}}

[data-testid="stChatInputSubmitButton"] svg {{
    fill: #FFFFFF !important;
    color: #FFFFFF !important;
}}

hr {{
    border-color: var(--border) !important;
}}

code {{
    background: var(--subtle) !important;
    color: var(--text) !important;
    padding: 1px 5px !important;
    border-radius: 4px !important;
    font-size: 13px !important;
}}

@media (max-width: 768px) {{
    .hero-title {{
        font-size: 28px;
    }}
    .hero-sub {{
        font-size: 16.5px;
    }}
    .block-container {{
        padding-left: 1rem !important;
        padding-right: 1rem !important;
    }}
}}
</style>
"""
