"""Reusable, XSS-safe enterprise HTML/SVG UI components for ForgeAI."""

from __future__ import annotations

import base64
import html
from pathlib import Path

import streamlit as st

_LOGO_PATH = Path(__file__).resolve().parent / "assets" / "forgeai_logo.png"
_LOGO_B64: str | None = None
if _LOGO_PATH.exists():
    _LOGO_B64 = base64.b64encode(_LOGO_PATH.read_bytes()).decode("ascii")

# Consistent Lucide outline SVG icons (uniform 1.75px stroke, geometric precision)
ICONS: dict[str, str] = {
    "layers": (
        '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" '
        'fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" '
        'stroke-linejoin="round"><polygon points="12 2 2 7 12 12 22 7 12 2"/>'
        '<polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/></svg>'
    ),
    "doc": (
        '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" '
        'fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" '
        'stroke-linejoin="round"><path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/>'
        '<path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M10 9H8"/><path d="M16 13H8"/><path d="M16 17H8"/></svg>'
    ),
    "play": (
        '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" '
        'fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" '
        'stroke-linejoin="round"><circle cx="12" cy="12" r="10"/>'
        '<polygon points="10 8 16 12 10 16 10 8"/></svg>'
    ),
    "info": (
        '<svg xmlns="http://www.w3.org/2000/svg" width="15" height="15" viewBox="0 0 24 24" '
        'fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" '
        'stroke-linejoin="round"><circle cx="12" cy="12" r="10"/>'
        '<path d="M12 16v-4"/><path d="M12 8h.01"/></svg>'
    ),
    "check_circle": (
        '<svg xmlns="http://www.w3.org/2000/svg" width="15" height="15" viewBox="0 0 24 24" '
        'fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" '
        'stroke-linejoin="round"><circle cx="12" cy="12" r="10"/>'
        '<path d="m9 12 2 2 4-4"/></svg>'
    ),
    "chat": (
        '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" '
        'fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" '
        'stroke-linejoin="round"><path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z"/></svg>'
    ),
    "chart": (
        '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" '
        'fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" '
        'stroke-linejoin="round"><path d="M3 3v16a2 2 0 0 0 2 2h16"/>'
        '<path d="M18 17V9"/><path d="M13 17V5"/><path d="M8 17v-3"/></svg>'
    ),
    "flask": (
        '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" '
        'fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" '
        'stroke-linejoin="round"><path d="M10 2v7.527a2 2 0 0 1-.211.896L4.72 20.55a1 1 0 0 0 .9 1.45h12.76a1 1 0 0 0 .9-1.45l-5.069-10.127A2 2 0 0 1 14 9.527V2"/>'
        '<path d="M8.5 2h7"/><path d="M7 16h10"/></svg>'
    ),
    "cpu": (
        '<svg xmlns="http://www.w3.org/2000/svg" width="13" height="13" viewBox="0 0 24 24" '
        'fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" '
        'stroke-linejoin="round"><rect width="16" height="16" x="4" y="4" rx="2"/>'
        '<rect width="6" height="6" x="9" y="9" rx="1"/><path d="M15 2v2"/><path d="M15 20v2"/>'
        '<path d="M2 15h2"/><path d="M2 9h2"/><path d="M20 15h2"/><path d="M20 9h2"/>'
        '<path d="M9 2v2"/><path d="M9 20v2"/></svg>'
    ),
    "sliders": (
        '<svg xmlns="http://www.w3.org/2000/svg" width="13" height="13" viewBox="0 0 24 24" '
        'fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" '
        'stroke-linejoin="round"><line x1="21" x2="14" y1="4" y2="4"/><line x1="10" x2="3" y1="4" y2="4"/>'
        '<line x1="21" x2="12" y1="12" y2="12"/><line x1="8" x2="3" y1="12" y2="12"/>'
        '<line x1="21" x2="16" y1="20" y2="20"/><line x1="12" x2="3" y1="20" y2="20"/>'
        '<line x1="14" x2="14" y1="2" y2="6"/><line x1="8" x2="8" y1="10" y2="14"/><line x1="16" x2="16" y1="18" y2="22"/></svg>'
    ),
    "shield_check": (
        '<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" '
        'fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" '
        'stroke-linejoin="round"><path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/>'
        '<path d="m9 12 2 2 4-4"/></svg>'
    ),
    "upload": (
        '<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" '
        'fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" '
        'stroke-linejoin="round"><path d="M4 14.899A7 7 0 1 1 15.71 8h1.79a4.5 4.5 0 0 1 2.5 8.242"/>'
        '<path d="M12 12v9"/><path d="m16 16-4-4-4 4"/></svg>'
    ),
    "wrench": (
        '<svg xmlns="http://www.w3.org/2000/svg" width="15" height="15" viewBox="0 0 24 24" '
        'fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" '
        'stroke-linejoin="round"><path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/></svg>'
    ),
}

_HERO_GEO_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="152" height="72" viewBox="0 0 152 72" fill="none" aria-hidden="true">'
    '<path d="M14 54C36 42 54 64 78 52C102 40 120 20 144 28" stroke="#E2DCF9" stroke-width="1.5" stroke-linecap="round"/>'
    '<path d="M8 62C36 52 56 68 88 58C112 50 130 34 148 38" stroke="#ECE8FC" stroke-width="1.25" stroke-linecap="round"/>'
    '<g transform="translate(74, 6)">'
    '<path d="M32 42L60 30L32 18L4 30L32 42Z" fill="#EFEBFD" stroke="#CFC4FA" stroke-width="1.1"/>'
    '<path d="M32 32L60 20L32 8L4 20L32 32Z" fill="#DFD6FA" stroke="#B7A4F7" stroke-width="1.15"/>'
    '<path d="M32 22L60 10L32 -2L4 10L32 22Z" transform="translate(0,4)" fill="url(#forgeHeroGrad)" stroke="#7C6DF2" stroke-width="1.2"/>'
    '<path d="M32 8.5L33.7 12.3L37.5 14L33.7 15.7L32 19.5L30.3 15.7L26.5 14L30.3 12.3L32 8.5Z" fill="#FFFFFF"/>'
    '</g>'
    '<defs><linearGradient id="forgeHeroGrad" x1="4" y1="8" x2="60" y2="24" gradientUnits="userSpaceOnUse">'
    '<stop stop-color="#8B7AF5"/><stop offset="1" stop-color="#5B45D6"/></linearGradient></defs>'
    '</svg>'
)


def get_logo_path() -> Path | None:
    """Return the local logo PNG path if it exists."""
    return _LOGO_PATH if _LOGO_PATH.exists() else None


def render_sidebar_brand() -> None:
    """Render the custom ForgeAI brand badge and title at the top of the dark sidebar."""
    if _LOGO_B64:
        logo_html = (
            f'<img class="forge-brand-logo" src="data:image/png;base64,{_LOGO_B64}" '
            'alt="ForgeAI Logo" width="36" height="36" decoding="async" />'
        )
    else:
        logo_html = ICONS["layers"]

    st.markdown(
        f"""
        <div class="forge-brand-wrap">
            <div class="forge-brand-mark">{logo_html}</div>
            <div class="forge-brand-text">
                <div class="forge-brand-title">ForgeAI</div>
                <div class="forge-brand-sub">Autonomous Agent Factory &amp; QA Harness</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_hero_header(title: str, subtitle_html: str, show_illustration: bool = False) -> None:
    """Render the main section title with optional subtle layered geometric illustration."""
    art_html = f'<div class="forge-hero-art">{_HERO_GEO_SVG}</div>' if show_illustration else ""
    st.markdown(
        f"""
        <div class="forge-hero-row">
            <div class="forge-hero-copy">
                <h1 class="forge-hero-title">{html.escape(title)}</h1>
                <p class="forge-hero-sub">{subtitle_html}</p>
            </div>
            {art_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_topbar_context(section_title: str) -> None:
    """Render an understated workspace breadcrumb on the left of the top bar."""
    safe_section = html.escape(section_title)
    st.markdown(
        f"""
        <div class="forge-topbar-context">
            <span class="forge-topbar-crumb-root">ForgeAI</span>
            <span class="forge-topbar-sep">/</span>
            <span class="forge-topbar-crumb-active">{safe_section}</span>
            <span class="forge-topbar-env-badge">QA Harness</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_section_label(label: str, icon_key: str = "") -> None:
    """Render compact uppercase section heading inside the dark sidebar with optional icon."""
    icon_html = f'<span class="forge-sb-ico">{ICONS[icon_key]}</span>' if icon_key in ICONS else ""
    st.markdown(
        f'<div class="forge-sb-section">{icon_html}<span>{html.escape(label)}</span></div>',
        unsafe_allow_html=True,
    )


def render_card_header(icon_key: str, title: str, subtitle: str = "") -> None:
    """Render an enterprise card header with a restrained violet icon badge."""
    svg = ICONS.get(icon_key, ICONS["doc"])
    desc_html = f'<div class="forge-card-desc">{html.escape(subtitle)}</div>' if subtitle else ""
    st.markdown(
        f"""
        <div class="forge-card-head">
            <div class="forge-card-icon">{svg}</div>
            <div>
                <div class="forge-card-title">{html.escape(title)}</div>
                {desc_html}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_section_label(label: str, right_meta: str = "", icon_key: str = "") -> None:
    """Render a compact bold form sub-label with optional Lucide icon and right metadata."""
    icon_html = f'<span class="forge-section-ico">{ICONS[icon_key]}</span>' if icon_key in ICONS else ""
    meta_html = (
        f'<span class="forge-section-meta">{html.escape(right_meta)}</span>'
        if right_meta
        else ""
    )
    st.markdown(
        f'<div class="forge-section-row">'
        f'<span class="forge-section-left">{icon_html}<span class="forge-form-section">{html.escape(label)}</span></span>'
        f"{meta_html}"
        f"</div>",
        unsafe_allow_html=True,
    )


def render_inline_hint(text: str, icon_key: str = "") -> None:
    """Render subtle helper copy below or alongside a form control."""
    icon_html = f'<span class="forge-hint-ico">{ICONS[icon_key]}</span>' if icon_key in ICONS else ""
    st.markdown(
        f'<div class="forge-inline-hint">{icon_html}<span>{html.escape(text)}</span></div>',
        unsafe_allow_html=True,
    )


def render_tool_registry_panel(tools: list[str]) -> None:
    """Render the restrained violet-tinted Tool Registry info callout."""
    chips = "".join(
        f'<span class="forge-tool-chip">{html.escape(t)}</span>'
        for t in tools
    )
    count_label = f"{len(tools)} tools" if len(tools) != 1 else "1 tool"
    st.markdown(
        f"""
        <div class="forge-tool-box">
            <div class="forge-tool-head">
                <div class="forge-tool-head-left">
                    {ICONS["wrench"]}
                    <span>Tool Registry Available</span>
                </div>
                <span class="forge-tool-count">{html.escape(count_label)}</span>
            </div>
            <div class="forge-tool-chips">{chips}</div>
            <div class="forge-tool-note">
                ForgeAI attaches only the tools the brief actually needs.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_cta_meta(items: list[str] | None = None) -> None:
    """Render concise capability highlights alongside the primary CTA button."""
    entries = items or ["Critic–Optimizer loop", "Verified evaluations", "Quality report"]
    badges = "".join(
        f'<span class="forge-cta-chip">{html.escape(item)}</span>'
        for item in entries
    )
    st.markdown(
        f'<div class="forge-cta-meta">{ICONS["check_circle"]}'
        f'<div class="forge-cta-chips">{badges}</div></div>',
        unsafe_allow_html=True,
    )
