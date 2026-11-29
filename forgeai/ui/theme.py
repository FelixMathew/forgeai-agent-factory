"""Enterprise design tokens and CSS stylesheet for ForgeAI Streamlit UI."""

from __future__ import annotations

import streamlit as st

DESIGN_TOKENS: dict[str, dict[str, str]] = {
    "colors": {
        "bg_app": "#F8F9FC",
        "bg_surface": "#FFFFFF",
        "bg_subtle": "#F3F4F8",
        "bg_sidebar": "#FFFFFF",
        "bg_sidebar_input": "#FFFFFF",
        "border_sidebar": "#DCE0EC",
        "border_subtle": "#E3E6EF",
        "border_strong": "#CBD2E0",
        "accent_primary": "#5B45D6",
        "accent_hover": "#4C37C4",
        "accent_tint": "#F4F1FE",
        "accent_tint_border": "#D8CEFC",
        "text_primary": "#111827",
        "text_secondary": "#5F6B7D",
        "text_muted": "#7C8799",
        "text_sidebar": "#111827",
        "text_sidebar_muted": "#5F6B7D",
        "status_ok": "#16A34A",
        "status_warn": "#D97706",
        "status_err": "#DC2626",
    },
    "spacing": {
        "xs": "4px",
        "sm": "8px",
        "md": "12px",
        "lg": "16px",
        "xl": "24px",
        "2xl": "32px",
    },
    "radius": {
        "sm": "6px",
        "md": "8px",
        "lg": "10px",
    },
    "shadows": {
        "card": "0 1px 2px rgba(15, 23, 42, 0.04)",
    },
    "controls": {
        "height": "38px",
        "button_height": "42px",
        "focus_ring": "0 0 0 2px #FFFFFF, 0 0 0 4px rgba(91, 69, 214, 0.40)",
    },
    "breakpoints": {
        "tablet": "1024px",
        "mobile": "767px",
    },
}


def inject_enterprise_css() -> None:
    """Inject restrained enterprise CSS built on DESIGN_TOKENS and Streamlit .st-key-* containers."""
    c = DESIGN_TOKENS["colors"]
    s = DESIGN_TOKENS["spacing"]
    r = DESIGN_TOKENS["radius"]
    sh = DESIGN_TOKENS["shadows"]
    ctrl = DESIGN_TOKENS["controls"]

    st.markdown(
        '<link rel="preconnect" href="https://fonts.googleapis.com" />'
        '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />'
        '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" />',
        unsafe_allow_html=True,
    )

    css = f"""<style>
    :root {{
        --bg-app: {c['bg_app']};
        --bg-surface: {c['bg_surface']};
        --bg-subtle: {c['bg_subtle']};
        --bg-sidebar: {c['bg_sidebar']};
        --bg-sidebar-input: {c['bg_sidebar_input']};
        --border-sidebar: {c['border_sidebar']};
        --border-subtle: {c['border_subtle']};
        --border-strong: {c['border_strong']};
        --accent-primary: {c['accent_primary']};
        --accent-hover: {c['accent_hover']};
        --accent-tint: {c['accent_tint']};
        --accent-tint-border: {c['accent_tint_border']};
        --text-primary: {c['text_primary']};
        --text-secondary: {c['text_secondary']};
        --text-muted: {c['text_muted']};
        --text-sidebar: {c['text_sidebar']};
        --text-sidebar-muted: {c['text_sidebar_muted']};
        --status-ok: {c['status_ok']};
        --status-warn: {c['status_warn']};
        --status-err: {c['status_err']};
        --space-1: {s['xs']};
        --space-2: {s['sm']};
        --space-3: {s['md']};
        --space-4: {s['lg']};
        --space-6: {s['xl']};
        --space-8: {s['2xl']};
        --radius-sm: {r['sm']};
        --radius-md: {r['md']};
        --radius-lg: {r['lg']};
        --shadow-card: {sh['card']};
        --control-h: {ctrl['height']};
        --btn-h: {ctrl['button_height']};
        --focus-ring: {ctrl['focus_ring']};
    }}

    /* Global surface & macOS-inspired typography */
    html, body, .stApp,
    .stApp h1, .stApp h2, .stApp h3, .stApp h4,
    .stApp p, .stApp label, .stApp input, .stApp textarea, .stApp button,
    .stApp div[role="tab"], .stApp div[role="radiogroup"], .stApp [role="dialog"],
    .stApp span:not([data-testid="stIconMaterial"]):not([translate="no"]):not(.forge-tool-chip) {{
        font-family: "Inter", -apple-system, BlinkMacSystemFont, "SF Pro Display", "SF Pro Text", "Segoe UI", Roboto, sans-serif !important;
    }}
    .stApp code, .stApp pre, .stApp code span, .forge-tool-chip {{
        font-family: "SFMono-Regular", ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace !important;
    }}
    html, body, .stApp {{
        background-color: var(--bg-app);
        color: var(--text-primary);
        -webkit-font-smoothing: antialiased;
        -moz-osx-font-smoothing: grayscale;
        text-rendering: optimizeLegibility;
        overflow-x: hidden;
    }}
    [data-testid="stIconMaterial"] {{
        font-family: "Material Symbols Rounded", "Material Icons", sans-serif !important;
        font-size: 17px !important;
        line-height: 1 !important;
    }}

    /* Keep Streamlit top chrome minimal while preserving mobile sidebar drawer button */
    header[data-testid="stHeader"] {{
        background: transparent;
        height: 2.5rem;
    }}
    [data-testid="stToolbar"] {{
        opacity: 0.7;
    }}

    .block-container {{
        max-width: 1380px;
        padding-top: 1.05rem;
        padding-bottom: 2.5rem;
        padding-left: 2rem;
        padding-right: 2rem;
    }}

    /* ---------------- Sidebar (Clean White SaaS Theme) ---------------- */
    section[data-testid="stSidebar"][aria-expanded="true"] {{
        background-color: var(--bg-sidebar) !important;
        border-right: 1px solid #E5E8F2 !important;
        width: 288px !important;
        min-width: 276px !important;
        max-width: 296px !important;
    }}
    section[data-testid="stSidebar"][aria-expanded="false"] {{
        min-width: 0 !important;
        width: 0 !important;
        border-right: none !important;
    }}
    section[data-testid="stSidebar"][aria-expanded="true"] > div:first-child,
    section[data-testid="stSidebar"] [data-testid="stSidebarContent"] {{
        background-color: var(--bg-sidebar) !important;
        height: 100vh !important;
        max-height: 100vh !important;
        min-height: 0 !important;
        overflow-y: auto !important;
        overflow-x: hidden !important;
        scrollbar-width: thin;
        scrollbar-color: #D1D5E2 transparent;
    }}
    section[data-testid="stSidebar"] [data-testid="stSidebarContent"]::-webkit-scrollbar {{
        width: 5px;
    }}
    section[data-testid="stSidebar"] [data-testid="stSidebarContent"]::-webkit-scrollbar-thumb {{
        background-color: #D1D5E2;
        border-radius: 999px;
    }}
    section[data-testid="stSidebar"] [data-testid="stSidebarHeader"] {{
        padding: 8px 12px 0 18px !important;
        min-height: 28px !important;
        height: auto !important;
        margin-bottom: 0 !important;
    }}
    section[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"] {{
        opacity: 1 !important;
        visibility: visible !important;
    }}
    section[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"] button {{
        color: #475569 !important;
        border-radius: var(--radius-sm) !important;
    }}
    section[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"] button:hover {{
        background-color: #F3F4F8 !important;
        color: #111827 !important;
    }}
    section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {{
        padding: 0 18px 14px 18px !important;
    }}
    section[data-testid="stSidebar"] [data-testid="stElementContainer"],
    section[data-testid="stSidebar"] [data-testid="stMarkdown"],
    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {{
        height: auto !important;
        min-height: 0 !important;
        overflow: visible !important;
    }}
    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"],
    .stMain [data-testid="stMarkdownContainer"]:has(.forge-card-head, .forge-section-row, .forge-inline-hint, .forge-tool-box, .forge-cta-meta, .forge-topbar-context, .forge-hero-row) {{
        margin-bottom: 0 !important;
    }}
    section[data-testid="stSidebar"] [data-testid="stElementContainer"]:has(.forge-brand-wrap) {{
        margin-bottom: 2px !important;
    }}
    section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {{
        gap: 0.24rem !important;
    }}
    section[data-testid="stSidebar"] hr {{
        margin: 0.28rem 0 !important;
        border: none !important;
        border-top: 1px solid #EAECF4 !important;
    }}
    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3,
    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] span,
    section[data-testid="stSidebar"] label {{
        color: var(--text-sidebar);
    }}
    section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] {{
        margin-bottom: 1px !important;
    }}
    section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {{
        font-size: 0.75rem !important;
        font-weight: 500 !important;
        color: #334155 !important;
        line-height: 1.25 !important;
    }}

    /* Sidebar White Inputs & Clean Dropdown */
    section[data-testid="stSidebar"] [data-testid="stTextInputRootElement"],
    section[data-testid="stSidebar"] [data-testid="stTextInputRootElement"] > div,
    section[data-testid="stSidebar"] [data-baseweb="input"],
    section[data-testid="stSidebar"] [data-baseweb="input"] > div,
    section[data-testid="stSidebar"] [data-baseweb="base-input"],
    section[data-testid="stSidebar"] [data-baseweb="base-input"] > div,
    section[data-testid="stSidebar"] [data-testid="stNumberInput"] > div,
    section[data-testid="stSidebar"] [data-testid="stNumberInputContainer"],
    section[data-testid="stSidebar"] [data-testid="stSelectbox"] > div > div,
    section[data-testid="stSidebar"] [data-testid="stSelectbox"] [role="combobox"],
    section[data-testid="stSidebar"] [data-baseweb="select"] > div,
    section[data-testid="stSidebar"] [data-baseweb="select"] div {{
        background-color: var(--bg-sidebar-input) !important;
        border-color: var(--border-sidebar) !important;
        color: var(--text-sidebar) !important;
        border-radius: var(--radius-md) !important;
        box-shadow: none !important;
        font-size: 0.81rem !important;
    }}
    section[data-testid="stSidebar"] [data-testid="stTextInputRootElement"],
    section[data-testid="stSidebar"] [data-testid="stNumberInputContainer"],
    section[data-testid="stSidebar"] [data-baseweb="select"] > div {{
        border: 1px solid var(--border-sidebar) !important;
        min-height: 33px !important;
        transition: border-color 140ms ease, box-shadow 140ms ease;
    }}
    section[data-testid="stSidebar"] [data-baseweb="base-input"],
    section[data-testid="stSidebar"] [data-baseweb="input"] {{
        border: none !important;
    }}
    section[data-testid="stSidebar"] input {{
        background-color: transparent !important;
        border: none !important;
        box-shadow: none !important;
        color: var(--text-sidebar) !important;
        border-radius: var(--radius-sm) !important;
        font-size: 0.81rem !important;
        font-variant-numeric: tabular-nums;
        min-height: 31px !important;
        padding-top: 0.16rem !important;
        padding-bottom: 0.16rem !important;
        text-overflow: ellipsis;
    }}
    section[data-testid="stSidebar"] [data-testid="stSelectbox"] svg,
    section[data-testid="stSidebar"] [data-baseweb="select"] svg {{
        fill: #475569 !important;
        color: #475569 !important;
    }}
    section[data-testid="stSidebar"] [data-testid="stTextInputRootElement"]:focus-within,
    section[data-testid="stSidebar"] [data-testid="stNumberInputContainer"]:focus-within,
    section[data-testid="stSidebar"] [data-baseweb="select"] > div:focus-within {{
        border-color: var(--accent-primary) !important;
        box-shadow: 0 0 0 3px rgba(91, 69, 214, 0.14) !important;
    }}
    section[data-testid="stSidebar"] [data-testid="stNumberInput"] button {{
        background-color: #F8F9FC !important;
        color: #334155 !important;
        border-left: 1px solid #E2E5F0 !important;
    }}
    section[data-testid="stSidebar"] [data-testid="stNumberInput"] button svg {{
        fill: #334155 !important;
        color: #334155 !important;
    }}
    section[data-testid="stSidebar"] [data-testid="stNumberInput"] button:hover {{
        background-color: #EFEBFD !important;
        color: var(--accent-primary) !important;
    }}
    section[data-testid="stSidebar"] [data-testid="stNumberInput"] button:hover svg {{
        fill: var(--accent-primary) !important;
        color: var(--accent-primary) !important;
    }}
    section[data-testid="stSidebar"] [data-testid="stSlider"] {{
        padding-top: 2px !important;
        padding-bottom: 2px !important;
    }}
    section[data-testid="stSidebar"] [data-testid="stSlider"] [data-testid="stSliderThumbValue"] {{
        color: var(--accent-primary) !important;
        font-weight: 600 !important;
        font-size: 0.80rem !important;
        font-variant-numeric: tabular-nums;
    }}

    /* Sidebar Alerts (high-contrast dark text inside semantic alert banner) */
    section[data-testid="stSidebar"] [data-testid="stAlert"],
    section[data-testid="stSidebar"] [role="alert"] {{
        border-radius: var(--radius-sm) !important;
    }}
    section[data-testid="stSidebar"] [data-testid="stAlert"] p,
    section[data-testid="stSidebar"] [data-testid="stAlert"] span,
    section[data-testid="stSidebar"] [role="alert"] p,
    section[data-testid="stSidebar"] [role="alert"] span {{
        color: #0F172A !important;
        font-size: 0.78rem !important;
        font-weight: 500 !important;
        line-height: 1.35 !important;
    }}

    /* Sidebar Expander — White card, light border, purple shield icon */
    section[data-testid="stSidebar"] [data-testid="stExpander"] {{
        background-color: #FFFFFF !important;
        border: 1px solid var(--border-sidebar) !important;
        border-radius: var(--radius-md) !important;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
        margin-top: 2px !important;
    }}
    section[data-testid="stSidebar"] [data-testid="stExpander"] details {{
        background-color: #FFFFFF !important;
        border-radius: var(--radius-md) !important;
    }}
    section[data-testid="stSidebar"] [data-testid="stExpander"] summary {{
        color: #111827 !important;
        font-size: 0.81rem !important;
        font-weight: 500 !important;
        padding: 0.36rem 0.70rem !important;
        min-height: 34px !important;
        border-radius: var(--radius-md) !important;
    }}
    section[data-testid="stSidebar"] [data-testid="stExpander"] summary:hover {{
        background-color: #F7F5FE !important;
    }}
    section[data-testid="stSidebar"] [data-testid="stExpander"] summary [data-testid="stIconMaterial"]:first-child {{
        color: var(--accent-primary) !important;
    }}
    section[data-testid="stSidebar"] [data-testid="stExpander"] summary svg {{
        color: #475569 !important;
        fill: #475569 !important;
    }}
    section[data-testid="stSidebar"] [data-testid="stExpander"] [data-testid="stExpanderDetails"] {{
        padding: 4px 12px 12px 12px !important;
    }}

    /* Sidebar Navigation Items (soft lavender active pill, crisp slate idle items) */
    section[data-testid="stSidebar"] .st-key-forge_nav_wrap [data-testid="stVerticalBlock"] {{
        gap: 0.18rem !important;
    }}
    section[data-testid="stSidebar"] .st-key-forge_nav_wrap button {{
        border-radius: var(--radius-md) !important;
        justify-content: flex-start !important;
        text-align: left !important;
        min-height: 33px !important;
        padding: 0.30rem 0.68rem !important;
        font-size: 0.84rem !important;
        box-shadow: none !important;
        gap: 9px !important;
        white-space: nowrap !important;
        transition: background-color 140ms ease, color 140ms ease, border-color 140ms ease;
    }}
    section[data-testid="stSidebar"] .st-key-forge_nav_wrap button > div {{
        justify-content: flex-start !important;
        width: 100% !important;
    }}
    section[data-testid="stSidebar"] .st-key-forge_nav_wrap button:focus-visible {{
        box-shadow: var(--focus-ring) !important;
        outline: none !important;
    }}
    section[data-testid="stSidebar"] [class*="st-key-forge_nav_idle_"] button {{
        background-color: transparent !important;
        border: 1px solid transparent !important;
        color: #1F2937 !important;
        font-weight: 500 !important;
    }}
    section[data-testid="stSidebar"] [class*="st-key-forge_nav_idle_"] button [data-testid="stIconMaterial"] {{
        color: #64748B !important;
    }}
    section[data-testid="stSidebar"] [class*="st-key-forge_nav_idle_"] button:hover {{
        background-color: #F4F2FC !important;
        color: #111827 !important;
    }}
    section[data-testid="stSidebar"] [class*="st-key-forge_nav_idle_"] button:hover [data-testid="stIconMaterial"] {{
        color: var(--accent-primary) !important;
    }}
    section[data-testid="stSidebar"] .st-key-forge_nav_active button {{
        background-color: #EFEBFD !important;
        border: 1px solid #DED7FA !important;
        color: var(--accent-primary) !important;
        font-weight: 600 !important;
    }}
    section[data-testid="stSidebar"] .st-key-forge_nav_active button * {{
        color: var(--accent-primary) !important;
    }}

    /* Sidebar Check LLM Connection Button — White with purple border, icon & text */
    section[data-testid="stSidebar"] .st-key-forge_conn_wrap button {{
        background-color: #FFFFFF !important;
        border: 1.5px solid var(--accent-primary) !important;
        color: var(--accent-primary) !important;
        border-radius: var(--radius-md) !important;
        justify-content: center !important;
        text-align: center !important;
        min-height: 37px !important;
        font-size: 0.83rem !important;
        font-weight: 600 !important;
        margin-top: 4px;
        box-shadow: none !important;
        transition: background-color 140ms ease, box-shadow 140ms ease;
    }}
    section[data-testid="stSidebar"] .st-key-forge_conn_wrap button * {{
        color: var(--accent-primary) !important;
    }}
    section[data-testid="stSidebar"] .st-key-forge_conn_wrap button:hover {{
        background-color: #F4F1FE !important;
    }}
    section[data-testid="stSidebar"] .st-key-forge_conn_wrap button:focus-visible {{
        box-shadow: var(--focus-ring) !important;
        outline: none !important;
    }}

    /* Sidebar Slider */
    section[data-testid="stSidebar"] [data-baseweb="slider"] div[role="slider"] {{
        background-color: var(--accent-primary) !important;
        border: 2px solid #FFFFFF !important;
        box-shadow: 0 0 0 1.5px var(--accent-primary) !important;
    }}

    /* ---------------- Top Application Bar ---------------- */
    .forge-topbar-divider {{
        border-bottom: 1px solid var(--border-subtle);
        margin-top: 6px;
        margin-bottom: 18px;
    }}

    /* Popover & Dialog triggers in Top Application Bar */
    .st-key-forge_topbar [data-testid="stPopover"] button,
    .st-key-forge_topbar [data-testid="stButton"] button {{
        background-color: var(--bg-surface) !important;
        border: 1px solid var(--border-subtle) !important;
        border-radius: var(--radius-md) !important;
        color: var(--text-primary) !important;
        min-height: 35px !important;
        padding: 4px 12px !important;
        font-size: 0.82rem !important;
        font-weight: 500 !important;
        letter-spacing: -0.005em;
        box-shadow: var(--shadow-card) !important;
        white-space: nowrap !important;
        transition: border-color 140ms ease, background-color 140ms ease;
    }}
    .st-key-forge_topbar [data-testid="stPopover"] button:hover,
    .st-key-forge_topbar [data-testid="stButton"] button:hover {{
        border-color: var(--border-strong) !important;
        background-color: #F8FAFC !important;
    }}

    /* Status Dot inside Topbar Status Popover */
    .st-key-forge_status_ok [data-testid="stPopover"] button::before,
    .st-key-forge_status_err [data-testid="stPopover"] button::before,
    .st-key-forge_status_unchecked [data-testid="stPopover"] button::before {{
        content: "";
        display: inline-block;
        width: 8px;
        height: 8px;
        border-radius: 999px;
        margin-right: 8px;
        flex-shrink: 0;
    }}
    .st-key-forge_status_ok [data-testid="stPopover"] button::before {{
        background-color: var(--status-ok);
    }}
    .st-key-forge_status_err [data-testid="stPopover"] button::before {{
        background-color: var(--status-err);
    }}
    .st-key-forge_status_unchecked [data-testid="stPopover"] button::before {{
        background-color: #94A3B8;
    }}

    /* Deploy Popover Primary Style */
    .st-key-forge_deploy_wrap [data-testid="stPopover"] button {{
        background-color: #3D318C !important;
        border-color: #3D318C !important;
        color: #FFFFFF !important;
        font-weight: 600 !important;
    }}
    .st-key-forge_deploy_wrap [data-testid="stPopover"] button:hover {{
        background-color: #312675 !important;
        border-color: #312675 !important;
    }}
    .st-key-forge_deploy_wrap [data-testid="stPopover"] button * {{
        color: #FFFFFF !important;
    }}
    .st-key-forge_deploy_wrap [data-testid="stPopover"] button svg {{
        fill: #FFFFFF !important;
    }}

    /* ---------------- Main Header & Tabs ---------------- */
    .forge-hero-row {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 20px;
        margin-bottom: 14px;
    }}
    .forge-hero-copy {{
        min-width: 0;
        flex: 1 1 auto;
    }}
    .forge-hero-art {{
        flex: 0 0 auto;
        display: flex;
        align-items: center;
        justify-content: flex-end;
        opacity: 0.96;
        pointer-events: none;
    }}
    @media (max-width: 820px) {{
        .forge-hero-art {{
            display: none;
        }}
    }}
    .forge-hero-title {{
        font-size: 1.72rem;
        font-weight: 700;
        letter-spacing: -0.028em;
        color: var(--text-primary);
        line-height: 1.18;
        margin: 0 0 6px 0;
    }}
    .forge-hero-sub {{
        font-size: 0.93rem;
        font-weight: 400;
        letter-spacing: -0.005em;
        color: var(--text-secondary);
        line-height: 1.5;
        margin: 0;
    }}

    .stTabs [data-baseweb="tab-list"] {{
        gap: 6px;
        border-bottom: 1px solid var(--border-subtle);
        padding-bottom: 0;
        margin-bottom: 18px;
    }}
    .stTabs [data-baseweb="tab"] {{
        height: 38px;
        padding: 6px 14px;
        border-radius: var(--radius-sm) var(--radius-sm) 0 0;
        background-color: transparent;
        color: var(--text-secondary);
        font-size: 0.86rem;
        font-weight: 500;
        border: 1px solid transparent;
        border-bottom: none;
        white-space: nowrap;
    }}
    .stTabs [data-baseweb="tab"]:hover {{
        color: var(--text-primary);
        background-color: #EFF1F6;
    }}
    .stTabs [aria-selected="true"] {{
        background-color: var(--accent-tint) !important;
        color: var(--accent-primary) !important;
        font-weight: 600 !important;
        border-color: var(--accent-tint-border) !important;
    }}
    .stTabs [data-baseweb="tab-highlight"] {{
        background-color: var(--accent-primary) !important;
        height: 2px !important;
    }}
    .stTabs [data-baseweb="tab-border"] {{
        display: none;
    }}

    /* ---------------- Surface Cards & Enterprise Polish ---------------- */
    .forge-brand-wrap {{
        display: flex;
        align-items: center;
        gap: 10px;
        padding: 0 2px 10px 2px;
        margin-bottom: 2px;
        border-bottom: 1px solid #EAECF4;
        min-width: 0;
        height: auto !important;
    }}
    .forge-brand-text {{
        min-width: 0;
        flex: 1 1 auto;
    }}
    .forge-brand-mark {{
        width: 38px;
        height: 38px;
        border-radius: 10px;
        background: var(--accent-primary);
        border: 1.5px solid #7C6DF2;
        color: #FFFFFF;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
        overflow: hidden;
        box-shadow: 0 2px 8px rgba(91, 69, 214, 0.22);
    }}
    .forge-brand-logo {{
        width: 100%;
        height: 100%;
        object-fit: cover;
        display: block;
    }}
    .forge-brand-title {{
        font-size: 1.04rem;
        font-weight: 700;
        color: var(--text-primary);
        letter-spacing: -0.02em;
        line-height: 1.15;
        white-space: nowrap;
    }}
    .forge-brand-sub {{
        font-size: 0.67rem;
        letter-spacing: -0.005em;
        color: var(--text-sidebar-muted);
        line-height: 1.32;
        margin-top: 2px;
        display: block;
    }}
    .forge-sb-section {{
        display: inline-flex;
        align-items: center;
        gap: 6px;
        font-size: 0.68rem;
        font-weight: 600;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        color: var(--accent-primary) !important;
        white-space: nowrap;
        margin: 2px 0 2px 0;
    }}
    section[data-testid="stSidebar"] .forge-sb-section span,
    section[data-testid="stSidebar"] .forge-sb-ico,
    section[data-testid="stSidebar"] .forge-sb-ico svg {{
        color: var(--accent-primary) !important;
    }}
    ul[data-baseweb="menu"],
    [data-baseweb="popover"] [role="listbox"] {{
        background-color: #FFFFFF !important;
        border: 1px solid #DCE0EC !important;
        border-radius: var(--radius-md) !important;
        color: #111827 !important;
    }}
    ul[data-baseweb="menu"] li:hover,
    [data-baseweb="popover"] [role="option"]:hover,
    [data-baseweb="popover"] [aria-selected="true"] {{
        background-color: #F4F1FE !important;
        color: var(--accent-primary) !important;
    }}
    .forge-section-row {{
        display: flex;
        align-items: baseline;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 8px;
        margin: 8px 0 3px 0;
    }}
    .forge-section-left {{
        display: inline-flex;
        align-items: center;
        gap: 6px;
    }}
    .forge-section-ico {{
        display: inline-flex;
        align-items: center;
        color: var(--accent-primary);
    }}
    .forge-hint-ico {{
        display: inline-flex;
        align-items: center;
        color: var(--accent-primary);
        margin-right: 5px;
        vertical-align: -2px;
    }}
    .forge-form-section {{
        font-size: 0.81rem;
        font-weight: 600;
        letter-spacing: -0.008em;
        color: var(--text-primary);
    }}
    .forge-section-meta {{
        font-size: 0.72rem;
        color: #6B7280;
    }}

    .forge-topbar-context {{
        display: inline-flex;
        align-items: center;
        gap: 8px;
        min-height: 34px;
        font-size: 0.82rem;
        color: var(--text-secondary);
        padding: 2px 0;
    }}
    .forge-topbar-crumb-root {{
        font-weight: 500;
        color: #6B7280;
    }}
    .forge-topbar-sep {{
        color: #CBD5E1;
        font-weight: 400;
    }}
    .forge-topbar-crumb-active {{
        font-weight: 600;
        color: var(--text-primary);
    }}
    .forge-topbar-env-badge {{
        display: inline-flex;
        align-items: center;
        padding: 2px 8px;
        border-radius: 999px;
        font-size: 0.70rem;
        font-weight: 600;
        letter-spacing: 0.02em;
        color: #5346D2;
        background-color: #F2F0FC;
        border: 1px solid #DFDBF7;
    }}

    /* Surface cards across Streamlit 1.50+ DOM ([data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"]) */
    .stMain [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .forge-card-head),
    .stMain [data-testid="stVerticalBlockBorderWrapper"] {{
        background-color: var(--bg-surface) !important;
        border: 1px solid #E2E6F0 !important;
        border-radius: var(--radius-lg) !important;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04), 0 4px 12px rgba(15, 23, 42, 0.025) !important;
        padding: 20px 22px 22px 22px !important;
        overflow: visible !important;
    }}
    .stMain [data-testid="stVerticalBlockBorderWrapper"] > div {{
        overflow: visible !important;
    }}

    /* Equal-height sibling surface cards on desktop viewports */
    @media (min-width: 768px) {{
        .stMain [data-testid="stHorizontalBlock"]:has(.forge-card-head) {{
            align-items: stretch !important;
        }}
        .stMain [data-testid="stHorizontalBlock"]:has(.forge-card-head) > [data-testid="stColumn"] {{
            display: flex !important;
            flex-direction: column !important;
        }}
        .stMain [data-testid="stHorizontalBlock"]:has(.forge-card-head) > [data-testid="stColumn"] > [data-testid="stVerticalBlock"] {{
            flex: 1 1 auto !important;
            height: 100% !important;
            display: flex !important;
            flex-direction: column !important;
        }}
        .stMain [data-testid="stHorizontalBlock"]:has(.forge-card-head) > [data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"]:has(> [data-testid="stVerticalBlock"] .forge-card-head),
        .stMain [data-testid="stHorizontalBlock"]:has(.forge-card-head) > [data-testid="stColumn"] > div > [data-testid="stVerticalBlock"] > [data-testid="stVerticalBlockBorderWrapper"] {{
            flex: 1 1 auto !important;
            height: 100% !important;
            display: flex !important;
            flex-direction: column !important;
        }}
        .stMain [data-testid="stHorizontalBlock"]:has(.forge-card-head) > [data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"]:has(> [data-testid="stVerticalBlock"] .forge-card-head) > [data-testid="stVerticalBlock"] {{
            flex: 1 1 auto !important;
            height: 100% !important;
        }}
    }}

    /* Crisp subdued inline helper text everywhere (overrides Streamlit markdown container 16px default) */
    .stMain .forge-inline-hint,
    .stMain [data-testid="stMarkdownContainer"] .forge-inline-hint {{
        font-size: 0.78rem !important;
        line-height: 1.4 !important;
        color: var(--text-secondary) !important;
        margin: 0 !important;
    }}

    /* Styled Groundability Guard row inside Execution Mode */
    .st-key-forge_guard_box {{
        background-color: #FAFBFD !important;
        border: 1px solid #E2E6F0 !important;
        border-radius: 9px !important;
        padding: 10px 14px 14px 14px !important;
        gap: 0.15rem !important;
        margin-top: 6px;
        margin-bottom: 6px;
        transition: border-color 150ms ease, background-color 150ms ease;
    }}
    .st-key-forge_guard_box:has(input:checked) {{
        background-color: #F6F5FD !important;
        border-color: #CFC9F6 !important;
    }}
    .st-key-forge_guard_box [data-testid="stCheckbox"] {{
        margin-bottom: 0 !important;
    }}
    .st-key-forge_guard_box [data-testid="stCheckbox"] label p {{
        font-weight: 600 !important;
        font-size: 0.85rem !important;
        color: var(--text-primary) !important;
    }}
    .st-key-forge_guard_box [data-testid="stElementContainer"],
    .st-key-forge_guard_box [data-testid="stMarkdown"],
    .st-key-forge_guard_box [data-testid="stMarkdownContainer"] {{
        min-height: auto !important;
        height: auto !important;
        margin-bottom: 0 !important;
    }}
    .st-key-forge_guard_box .forge-inline-hint {{
        margin-left: 26px !important;
        margin-top: 0 !important;
        line-height: 1.35 !important;
    }}

    /* Refined File Uploader Dropzone */
    .stMain [data-testid="stFileUploaderDropzone"] {{
        background-color: #FAFBFD !important;
        border: 1.5px dashed #CBD2E1 !important;
        border-radius: var(--radius-md) !important;
        padding: 12px 14px !important;
        transition: border-color 150ms ease, background-color 150ms ease;
    }}
    .stMain [data-testid="stFileUploaderDropzone"]:hover {{
        border-color: #8E82EC !important;
        background-color: #F7F6FE !important;
    }}

    /* Refined Metric & DataFrame surfaces */
    .stMain [data-testid="stMetric"] {{
        background-color: var(--bg-surface);
        border: 1px solid #E2E6F0;
        border-top: 2px solid var(--accent-primary);
        border-radius: var(--radius-md);
        padding: 12px 14px !important;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
    }}
    .stMain [data-testid="stMetricValue"] {{
        font-variant-numeric: tabular-nums;
    }}

    .forge-card-head {{
        display: flex;
        align-items: flex-start;
        gap: 12px;
        margin-bottom: 14px;
        padding-bottom: 12px;
        border-bottom: 1px solid #EEF0F6;
    }}
    .forge-card-icon {{
        width: 36px;
        height: 36px;
        border-radius: var(--radius-md);
        background-color: var(--accent-tint);
        border: 1px solid var(--accent-tint-border);
        color: var(--accent-primary);
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }}
    .forge-card-title {{
        font-size: 1.05rem;
        font-weight: 600;
        color: var(--text-primary);
        line-height: 1.25;
        margin: 0;
    }}
    .forge-card-desc {{
        font-size: 0.82rem;
        color: var(--text-secondary);
        margin: 2px 0 0 0;
    }}

    /* Form Controls in Main Workspace */
    .stMain [data-testid="stWidgetLabel"] p {{
        font-size: 0.83rem;
        font-weight: 600;
        color: var(--text-primary);
    }}
    .stMain input[type="text"],
    .stMain input[type="number"],
    .stMain textarea,
    .stMain [data-baseweb="select"] > div {{
        background-color: var(--bg-surface) !important;
        border: 1px solid var(--border-subtle) !important;
        border-radius: var(--radius-sm) !important;
        color: var(--text-primary) !important;
        font-size: 0.87rem !important;
    }}
    .stMain textarea:focus,
    .stMain input:focus {{
        border-color: var(--accent-primary) !important;
        box-shadow: var(--focus-ring) !important;
    }}

    /* File Uploader Dropzone */
    .stMain [data-testid="stFileUploaderDropzone"] {{
        background-color: #FAFBFD;
        border: 1.5px dashed #CBD5E1;
        border-radius: var(--radius-md);
        padding: 14px 16px;
    }}
    .stMain [data-testid="stFileUploaderDropzone"]:hover {{
        border-color: var(--accent-primary);
        background-color: #F8F6FF;
    }}

    /* Pipeline Mode Card-Radio Styling (wrap both option label & caption inside card) */
    .st-key-forge_mode_radio [data-testid="stElementContainer"],
    .st-key-forge_mode_radio [data-testid="stRadio"],
    .st-key-forge_mode_radio [data-testid="stRadioGroup"] {{
        width: 100% !important;
        max-width: 100% !important;
        display: flex !important;
        flex-direction: column !important;
        align-items: stretch !important;
    }}
    .st-key-forge_mode_radio [data-testid="stRadioGroup"] {{
        gap: 8px !important;
    }}
    .st-key-forge_mode_radio [data-testid="stRadioGroup"] > div {{
        width: 100% !important;
        max-width: 100% !important;
        box-sizing: border-box !important;
        align-self: stretch !important;
        background-color: var(--bg-surface) !important;
        border: 1px solid var(--border-subtle) !important;
        border-radius: var(--radius-md) !important;
        padding: 11px 14px !important;
        margin: 0 !important;
        transition: border-color 120ms ease, background-color 120ms ease;
    }}
    .st-key-forge_mode_radio [data-testid="stRadioGroup"] > div:hover {{
        border-color: var(--border-strong) !important;
    }}
    .st-key-forge_mode_radio [data-testid="stRadioGroup"] > div[data-selected="true"],
    .st-key-forge_mode_radio [data-testid="stRadioGroup"] > div:has(input:checked) {{
        background-color: var(--accent-tint) !important;
        border-color: var(--accent-primary) !important;
    }}
    .st-key-forge_mode_radio [data-testid="stRadioOption"] p {{
        font-weight: 600 !important;
        font-size: 0.86rem !important;
        color: var(--text-primary) !important;
    }}

    /* Tool Registry Info Panel */
    .forge-tool-box {{
        background-color: #F7F6FD;
        border: 1px solid #E2DEF6;
        border-radius: var(--radius-md);
        padding: 14px 16px;
        margin: 10px 0 4px 0;
    }}
    .forge-tool-head {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 8px;
        margin-bottom: 8px;
        font-size: 0.82rem;
        font-weight: 600;
        color: #1E2433;
    }}
    .forge-tool-head-left {{
        display: inline-flex;
        align-items: center;
        gap: 7px;
        color: #5346D2;
    }}
    .forge-tool-head-left span {{
        color: #1E2433;
    }}
    .forge-tool-count {{
        font-size: 0.71rem;
        font-weight: 600;
        color: #5346D2;
        background-color: #ECE9FB;
        border-radius: 999px;
        padding: 2px 8px;
    }}
    .forge-tool-chips {{
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
        margin-bottom: 8px;
    }}
    .forge-tool-chip {{
        display: inline-flex;
        align-items: center;
        padding: 3px 8px;
        background-color: #FFFFFF;
        border: 1px solid #DFDBF5;
        border-radius: 6px;
        font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
        font-size: 0.74rem;
        color: #363C4E;
    }}
    .forge-tool-note {{
        font-size: 0.76rem;
        color: #5E677D;
        line-height: 1.4;
    }}

    /* CTA Metadata Strip */
    .forge-cta-chips {{
        display: inline-flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 6px;
    }}
    .forge-cta-chip {{
        display: inline-flex;
        align-items: center;
        padding: 3px 9px;
        background-color: #F4F5F8;
        border: 1px solid #E5E8F0;
        border-radius: 999px;
        font-size: 0.76rem;
        font-weight: 500;
        color: #475069;
    }}
    /* Primary Action Button & Row */
    .st-key-forge_cta_wrap button[data-testid="stBaseButton-primary"] {{
        background-color: var(--accent-primary) !important;
        border: 1px solid var(--accent-primary) !important;
        color: #FFFFFF !important;
        border-radius: var(--radius-md) !important;
        min-height: var(--btn-h) !important;
        padding: 0.55rem 1.35rem !important;
        font-size: 0.9rem !important;
        font-weight: 600 !important;
        box-shadow: 0 1px 2px rgba(79, 59, 204, 0.22) !important;
        transition: background-color 140ms ease, border-color 140ms ease, transform 100ms ease;
    }}
    .st-key-forge_cta_wrap button[data-testid="stBaseButton-primary"]:hover {{
        background-color: var(--accent-hover) !important;
        border-color: var(--accent-hover) !important;
    }}
    .st-key-forge_cta_wrap button[data-testid="stBaseButton-primary"]:focus-visible {{
        box-shadow: var(--focus-ring) !important;
        outline: none !important;
    }}
    .forge-cta-meta {{
        display: flex;
        align-items: center;
        flex-wrap: wrap;
        gap: 8px;
        min-height: var(--btn-h);
        font-size: 0.82rem;
        color: var(--text-secondary);
    }}
    .forge-cta-meta svg {{
        color: #16A34A;
        flex-shrink: 0;
    }}

    /* Tools Registry grid & capability cards */
    .forge-tool-registry-meta {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 8px;
        margin-bottom: 6px;
    }}
    .forge-tool-registry-badge {{
        display: inline-flex;
        align-items: center;
        padding: 2px 8px;
        border-radius: 999px;
        font-size: 0.70rem;
        font-weight: 600;
        background-color: #F2F0FC;
        color: #5346D2;
        border: 1px solid #DFDBF7;
    }}

    /* ---------------- Responsive Breakpoints ---------------- */
    @media (max-width: 1120px) {{
        .st-key-forge_topbar [data-testid="stHorizontalBlock"] {{
            flex-wrap: wrap !important;
            justify-content: flex-end !important;
            gap: 8px !important;
        }}
        .st-key-forge_topbar [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {{
            width: auto !important;
            flex: 0 1 auto !important;
            min-width: 96px !important;
        }}
    }}
    @media (max-width: 960px) {{
        .st-key-forge_topbar [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:first-child {{
            display: none !important;
        }}
    }}

    @media (max-width: 1024px) {{
        .block-container {{
            padding-left: 1.25rem;
            padding-right: 1.25rem;
        }}
        section[data-testid="stSidebar"][aria-expanded="true"] {{
            min-width: 256px !important;
            max-width: 268px !important;
            width: 264px !important;
        }}
    }}

    @media (max-width: 767px) {{
        section[data-testid="stSidebar"][aria-expanded="true"] {{
            min-width: 272px !important;
            max-width: 85vw !important;
            width: 280px !important;
        }}
        .block-container {{
            padding-left: 0.85rem;
            padding-right: 0.85rem;
            padding-top: 2.35rem;
        }}
        .forge-hero-title {{
            font-size: 1.35rem;
        }}
        .stTabs [data-baseweb="tab-list"] {{
            overflow-x: auto;
            flex-wrap: nowrap;
            scrollbar-width: thin;
        }}
        .stMain [data-testid="stHorizontalBlock"] {{
            flex-direction: column !important;
            gap: 0.75rem !important;
        }}
        .stMain [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {{
            width: 100% !important;
            flex: 1 1 100% !important;
        }}
        .st-key-forge_cta_wrap button {{
            width: 100% !important;
        }}
    }}
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)
