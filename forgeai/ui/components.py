"""Reusable, XSS-safe enterprise HTML/SVG UI components for ForgeAI."""

from __future__ import annotations

import html
import streamlit as st

# Crisp 16px Lucide-style outline SVG icons (single stroke width, clean geometric paths)
ICONS: dict[str, str] = {
    "layers": (
        '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" '
        'fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" '
        'stroke-linejoin="round"><polygon points="12 2 2 7 12 12 22 7 12 2"/>'
        '<polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/></svg>'
    ),
    "doc": (
        '<svg xmlns="http://www.w3.org/2000/svg" width="17" height="17" viewBox="0 0 24 24" '
        'fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" '
        'stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>'
        '<polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/>'
        '<line x1="16" y1="17" x2="8" y2="17"/><line x1="10" y1="9" x2="8" y2="9"/></svg>'
    ),
    "play": (
        '<svg xmlns="http://www.w3.org/2000/svg" width="17" height="17" viewBox="0 0 24 24" '
        'fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" '
        'stroke-linejoin="round"><circle cx="12" cy="12" r="10"/>'
        '<polygon points="10 8 16 12 10 16 10 8"/></svg>'
    ),
    "info": (
        '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" '
        'fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" '
        'stroke-linejoin="round"><circle cx="12" cy="12" r="10"/>'
        '<line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></svg>'
    ),
    "check_circle": (
        '<svg xmlns="http://www.w3.org/2000/svg" width="15" height="15" viewBox="0 0 24 24" '
        'fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" '
        'stroke-linejoin="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/>'
        '<polyline points="22 4 12 14.01 9 11.01"/></svg>'
    ),
    "chat": (
        '<svg xmlns="http://www.w3.org/2000/svg" width="17" height="17" viewBox="0 0 24 24" '
        'fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" '
        'stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>'
    ),
    "chart": (
        '<svg xmlns="http://www.w3.org/2000/svg" width="17" height="17" viewBox="0 0 24 24" '
        'fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" '
        'stroke-linejoin="round"><line x1="18" y1="20" x2="18" y2="10"/>'
        '<line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg>'
    ),
    "flask": (
        '<svg xmlns="http://www.w3.org/2000/svg" width="17" height="17" viewBox="0 0 24 24" '
        'fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" '
        'stroke-linejoin="round"><path d="M9 3h6"/><path d="M10 9V3"/><path d="M14 9V3"/>'
        '<path d="M10 9l-4.5 9.1A2 2 0 0 0 7.3 21h9.4a2 2 0 0 0 1.8-2.9L14 9z"/></svg>'
    ),
}


def render_sidebar_brand() -> None:
    """Render the brand monogram and title at the top of the dark sidebar."""
    st.markdown(
        f"""
        <div class="forge-brand-wrap">
            <div class="forge-brand-mark">{ICONS["layers"]}</div>
            <div class="forge-brand-text">
                <div class="forge-brand-title">ForgeAI</div>
                <div class="forge-brand-sub">Autonomous Agent Factory &amp; QA Harness</div>
            </div>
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


def render_sidebar_section_label(label: str) -> None:
    """Render compact uppercase section divider heading inside the dark sidebar."""
    st.markdown(
        f'<div class="forge-sb-section">{html.escape(label)}</div>',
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


def render_section_label(label: str, right_meta: str = "") -> None:
    """Render a compact bold form sub-label with optional right-aligned metadata."""
    meta_html = (
        f'<span class="forge-section-meta">{html.escape(right_meta)}</span>'
        if right_meta
        else ""
    )
    st.markdown(
        f'<div class="forge-section-row">'
        f'<span class="forge-form-section">{html.escape(label)}</span>'
        f"{meta_html}"
        f"</div>",
        unsafe_allow_html=True,
    )


def render_inline_hint(text: str) -> None:
    """Render subtle helper copy below or alongside a form control."""
    st.markdown(
        f'<div class="forge-inline-hint">{html.escape(text)}</div>',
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
                    {ICONS["info"]}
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
