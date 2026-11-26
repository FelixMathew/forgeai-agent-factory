"""Reusable semantic HTML/SVG components for ForgeAI's enterprise UI."""

from __future__ import annotations

import html
import streamlit as st

ICONS: dict[str, str] = {
    "layers": (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        '<polygon points="12 2 2 7 12 12 22 7 12 2"/>'
        '<polyline points="2 17 12 22 22 17"/>'
        '<polyline points="2 12 12 17 22 12"/></svg>'
    ),
    "doc": (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>'
        '<polyline points="14 2 14 8 20 8"/>'
        '<line x1="16" y1="13" x2="8" y2="13"/>'
        '<line x1="16" y1="17" x2="8" y2="17"/></svg>'
    ),
    "play": (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="12" cy="12" r="10"/>'
        '<polygon points="10 8 16 12 10 16 10 8"/></svg>'
    ),
    "info": (
        '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#5B45D6" '
        'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="12" cy="12" r="10"/>'
        '<line x1="12" y1="16" x2="12" y2="12"/>'
        '<line x1="12" y1="8" x2="12.01" y2="8"/></svg>'
    ),
    "check_circle": (
        '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#5F6B7D" '
        'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/>'
        '<polyline points="22 4 12 14.01 9 11.01"/></svg>'
    ),
    "chat": (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>'
    ),
    "chart": (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        '<line x1="18" y1="20" x2="18" y2="10"/>'
        '<line x1="12" y1="20" x2="12" y2="4"/>'
        '<line x1="6" y1="20" x2="6" y2="14"/></svg>'
    ),
    "flask": (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M9 3h6"/>'
        '<path d="M10 3v6l-5 9a2 2 0 0 0 1.7 3h10.6a2 2 0 0 0 1.7-3l-5-9V3"/></svg>'
    ),
}


def render_sidebar_brand() -> None:
    st.markdown(
        f"""
        <div style="display:flex;align-items:center;gap:10px;margin-bottom:4px;">
            <div style="width:32px;height:32px;border-radius:8px;background:#5B45D6;
                        color:#FFFFFF;display:flex;align-items:center;justify-content:center;flex-shrink:0;">
                {ICONS['layers']}
            </div>
            <div>
                <div style="font-size:1.08rem;font-weight:700;color:#FFFFFF;line-height:1.15;">ForgeAI</div>
                <div style="font-size:0.72rem;color:#9CA3AF;line-height:1.25;">Autonomous Agent Factory &amp; QA Harness</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_section_label(title: str) -> None:
    st.markdown(
        f'<div style="font-size:0.71rem;font-weight:600;letter-spacing:0.06em;text-transform:uppercase;'
        f'color:#9CA3AF;margin:10px 0 8px 0;">{html.escape(title)}</div>',
        unsafe_allow_html=True,
    )


def render_card_header(icon_key: str, title: str, description: str) -> None:
    svg = ICONS.get(icon_key, ICONS["doc"])
    st.markdown(
        f"""
        <div class="forge-card-head">
            <div class="forge-card-icon">{svg}</div>
            <div>
                <div class="forge-card-title">{html.escape(title)}</div>
                <div class="forge-card-desc">{html.escape(description)}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_section_label(title: str, right_hint: str = "") -> None:
    right_html = (
        f'<span style="font-size:0.77rem;font-weight:400;color:#64748B;">{html.escape(right_hint)}</span>'
        if right_hint
        else ""
    )
    st.markdown(
        f'<div style="display:flex;justify-content:space-between;align-items:baseline;margin:8px 0 4px 0;">'
        f'<span style="font-size:0.83rem;font-weight:600;color:#111827;">{html.escape(title)}</span>'
        f'{right_html}</div>',
        unsafe_allow_html=True,
    )


def render_inline_hint(text: str) -> None:
    st.markdown(
        f'<div style="font-size:0.78rem;color:#64748B;margin:-6px 0 10px 26px;">{html.escape(text)}</div>',
        unsafe_allow_html=True,
    )


def render_tool_registry_panel(tools: list[str]) -> None:
    chips = "".join(f'<span class="forge-chip">{html.escape(t)}</span>' for t in tools)
    st.markdown(
        f"""
        <div class="forge-tool-box">
            <div class="forge-tool-box-head">{ICONS['info']}<span>Tool Registry Available</span></div>
            <div class="forge-tool-chips">{chips}</div>
            <p class="forge-tool-foot">ForgeAI attaches only the tools the brief actually needs.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_status_pill(provider: str, model: str, health_state: dict | None) -> str:
    if health_state is None:
        dot_color = "#94A3B8"
        status_label = f"{provider} · {model} (unchecked)"
    elif health_state.get("ok"):
        dot_color = "#16A34A"
        status_label = f"{provider} · {model} (connected)"
    else:
        dot_color = "#DC2626"
        status_label = f"{provider} · {model} (offline)"
    return (
        f'<div class="forge-status-chip">'
        f'<span class="forge-dot" style="background:{dot_color};"></span>'
        f'<span>{html.escape(status_label)}</span></div>'
    )
