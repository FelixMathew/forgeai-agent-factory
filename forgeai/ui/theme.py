"""Enterprise design tokens and CSS stylesheet for ForgeAI Streamlit UI."""

from __future__ import annotations

import streamlit as st

DESIGN_TOKENS: dict[str, dict[str, str]] = {
    "colors": {
        "bg_app": "#F8F9FC",
        "bg_surface": "#FFFFFF",
        "bg_subtle": "#F3F4F8",
        "bg_sidebar": "#181A24",
        "bg_sidebar_input": "#232635",
        "border_sidebar": "#32364A",
        "border_subtle": "#E3E6EF",
        "border_strong": "#CBD2E0",
        "accent_primary": "#5B45D6",
        "accent_hover": "#4C37C4",
        "accent_tint": "#F4F1FE",
        "accent_tint_border": "#D8CEFC",
        "text_primary": "#111827",
        "text_secondary": "#5F6B7D",
        "text_muted": "#7C8799",
        "text_sidebar": "#F1F5F9",
        "text_sidebar_muted": "#9CA3AF",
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

    css = f"""
    <style>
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

    /* Global surface & typography */
    html, body, .stApp {{
        background-color: var(--bg-app);
        color: var(--text-primary);
        font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
        overflow-x: hidden;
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

    /* ---------------- Sidebar ---------------- */
    section[data-testid="stSidebar"] {{
        background-color: var(--bg-sidebar);
        border-right: 1px solid #262938;
        min-width: 272px;
        max-width: 288px;
    }}
    section[data-testid="stSidebar"] > div:first-child {{
        background-color: var(--bg-sidebar);
        padding-top: 1.0rem;
        padding-bottom: 1.25rem;
    }}
    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3,
    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] span,
    section[data-testid="stSidebar"] label {{
        color: var(--text-sidebar);
    }}
    section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {{
        font-size: 0.77rem;
        font-weight: 500;
        color: #CBD5E1;
        margin-bottom: 4px;
    }}
    section[data-testid="stSidebar"] hr {{
        border-color: #2B2F42;
        margin: 12px 0;
    }}

    /* Sidebar Inputs & Dark Dropdown */
    section[data-testid="stSidebar"] input,
    section[data-testid="stSidebar"] [data-testid="stSelectbox"] > div > div,
    section[data-testid="stSidebar"] [data-testid="stSelectbox"] [role="combobox"],
    section[data-testid="stSidebar"] [data-testid="stSelectbox"] button,
    section[data-testid="stSidebar"] [data-baseweb="select"] > div,
    section[data-testid="stSidebar"] [data-baseweb="select"] div,
    section[data-testid="stSidebar"] [data-testid="stNumberInput"] > div {{
        background-color: var(--bg-sidebar-input) !important;
        border-color: var(--border-sidebar) !important;
        color: var(--text-sidebar) !important;
        border-radius: var(--radius-sm) !important;
        font-size: 0.83rem !important;
    }}
    section[data-testid="stSidebar"] [data-testid="stSelectbox"] svg,
    section[data-testid="stSidebar"] [data-baseweb="select"] svg {{
        fill: #CBD5E1 !important;
        color: #CBD5E1 !important;
    }}
    section[data-testid="stSidebar"] input:focus {{
        border-color: var(--accent-primary) !important;
        box-shadow: 0 0 0 2px rgba(91, 69, 214, 0.35) !important;
    }}
    section[data-testid="stSidebar"] [data-testid="stNumberInput"] button {{
        background-color: #2A2E40 !important;
        color: #E2E8F0 !important;
        border-left: 1px solid var(--border-sidebar) !important;
    }}
    section[data-testid="stSidebar"] [data-testid="stNumberInput"] button svg {{
        fill: #E2E8F0 !important;
        color: #E2E8F0 !important;
    }}
    section[data-testid="stSidebar"] [data-testid="stNumberInput"] button:hover {{
        background-color: #363B52 !important;
        color: #FFFFFF !important;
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

    /* Sidebar Expander */
    section[data-testid="stSidebar"] [data-testid="stExpander"] {{
        background-color: #1F2230;
        border: 1px solid var(--border-sidebar);
        border-radius: var(--radius-sm);
    }}
    section[data-testid="stSidebar"] [data-testid="stExpander"] summary {{
        color: #CBD5E1;
        font-size: 0.81rem;
    }}

    /* Sidebar Navigation Items (deterministic active vs idle containers) */
    section[data-testid="stSidebar"] .st-key-forge_nav_wrap button {{
        border-radius: var(--radius-md) !important;
        justify-content: flex-start !important;
        text-align: left !important;
        min-height: 36px !important;
        padding: 0.42rem 0.78rem !important;
        font-size: 0.85rem !important;
        box-shadow: none !important;
        gap: 8px !important;
    }}
    section[data-testid="stSidebar"] .st-key-forge_nav_wrap button > div {{
        justify-content: flex-start !important;
        width: 100% !important;
    }}
    section[data-testid="stSidebar"] [class*="st-key-forge_nav_idle_"] button {{
        background-color: transparent !important;
        border: 1px solid transparent !important;
        color: #CBD5E1 !important;
        font-weight: 500 !important;
    }}
    section[data-testid="stSidebar"] [class*="st-key-forge_nav_idle_"] button:hover {{
        background-color: rgba(255, 255, 255, 0.07) !important;
        color: #FFFFFF !important;
    }}
    section[data-testid="stSidebar"] .st-key-forge_nav_active button {{
        background-color: var(--accent-primary) !important;
        border: 1px solid #6D58E6 !important;
        color: #FFFFFF !important;
        font-weight: 600 !important;
    }}

    /* Sidebar Check LLM Connection Button */
    section[data-testid="stSidebar"] .st-key-forge_conn_wrap button {{
        background-color: var(--bg-sidebar-input) !important;
        border: 1px solid #4A4485 !important;
        color: #F1F5F9 !important;
        border-radius: var(--radius-sm) !important;
        justify-content: center !important;
        text-align: center !important;
        min-height: 36px !important;
        font-size: 0.83rem !important;
        font-weight: 500 !important;
        margin-top: 4px;
    }}
    section[data-testid="stSidebar"] .st-key-forge_conn_wrap button:hover {{
        background-color: #2E3248 !important;
        border-color: #6B57E0 !important;
        color: #FFFFFF !important;
    }}

    /* Sidebar Slider */
    section[data-testid="stSidebar"] [data-baseweb="slider"] div[role="slider"] {{
        background-color: #FFFFFF !important;
        border: 2px solid var(--accent-primary) !important;
    }}

    /* ---------------- Top Application Bar ---------------- */
    .forge-topbar-divider {{
        border-bottom: 1px solid var(--border-subtle);
        margin-top: 6px;
        margin-bottom: 18px;
    }}

    /* Popover triggers in Top Application Bar */
    .st-key-forge_topbar [data-testid="stPopover"] button {{
        background-color: var(--bg-surface) !important;
        border: 1px solid var(--border-subtle) !important;
        border-radius: var(--radius-md) !important;
        color: var(--text-primary) !important;
        min-height: 35px !important;
        padding: 4px 12px !important;
        font-size: 0.82rem !important;
        font-weight: 500 !important;
        box-shadow: var(--shadow-card) !important;
        white-space: nowrap !important;
    }}
    .st-key-forge_topbar [data-testid="stPopover"] button:hover {{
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
    .forge-hero-title {{
        font-size: 1.75rem;
        font-weight: 700;
        letter-spacing: -0.02em;
        color: var(--text-primary);
        line-height: 1.2;
        margin: 0 0 6px 0;
    }}
    .forge-hero-sub {{
        font-size: 0.94rem;
        color: var(--text-secondary);
        line-height: 1.45;
        margin: 0 0 18px 0;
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

    /* ---------------- Surface Cards ---------------- */
    .stMain [data-testid="stVerticalBlockBorderWrapper"] {{
        background-color: var(--bg-surface);
        border: 1px solid var(--border-subtle) !important;
        border-radius: var(--radius-lg) !important;
        box-shadow: var(--shadow-card);
        padding: 18px 20px;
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
        background-color: var(--accent-tint);
        border: 1px solid var(--accent-tint-border);
        border-radius: var(--radius-md);
        padding: 12px 14px;
        margin-top: 8px;
    }}
    .forge-tool-box-head {{
        display: flex;
        align-items: center;
        gap: 8px;
        font-size: 0.84rem;
        font-weight: 600;
        color: var(--text-primary);
        margin-bottom: 8px;
    }}
    .forge-tool-chips {{
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
        margin-bottom: 8px;
    }}
    .forge-chip {{
        display: inline-block;
        background-color: var(--bg-surface);
        border: 1px solid #D5D9E5;
        border-radius: var(--radius-sm);
        padding: 2px 8px;
        font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
        font-size: 0.76rem;
        color: #334155;
    }}
    .forge-tool-foot {{
        font-size: 0.79rem;
        color: var(--text-secondary);
        margin: 0;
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
        box-shadow: none !important;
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
        gap: 8px;
        min-height: var(--btn-h);
        font-size: 0.84rem;
        color: var(--text-secondary);
    }}

    /* Metric cards in Reports */
    [data-testid="stMetric"] {{
        background-color: var(--bg-surface);
        border: 1px solid var(--border-subtle);
        border-radius: var(--radius-md);
        padding: 12px 14px;
        box-shadow: var(--shadow-card);
    }}

    /* ---------------- Responsive Breakpoints ---------------- */
    @media (max-width: 1120px) {{
        .st-key-forge_topbar [data-testid="stHorizontalBlock"] {{
            flex-wrap: wrap !important;
            justify-content: flex-end !important;
            gap: 8px !important;
        }}
        .st-key-forge_topbar [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:first-child {{
            display: none !important;
        }}
        .st-key-forge_topbar [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {{
            width: auto !important;
            flex: 0 1 auto !important;
            min-width: 96px !important;
        }}
    }}

    @media (max-width: 1024px) {{
        .block-container {{
            padding-left: 1.25rem;
            padding-right: 1.25rem;
        }}
        section[data-testid="stSidebar"] {{
            min-width: 244px;
            max-width: 256px;
        }}
    }}

    @media (max-width: 767px) {{
        .block-container {{
            padding-left: 0.85rem;
            padding-right: 0.85rem;
            padding-top: 0.85rem;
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
