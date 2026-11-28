"""Current date and date-offset utility tool."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any


def run_current_date(offset_days: int = 0) -> dict[str, Any]:
    """Return current UTC/local date and optional target date with day offset."""
    try:
        offset = int(offset_days if offset_days is not None else 0)
    except (TypeError, ValueError):
        return {"ok": False, "error": f"Invalid offset_days '{offset_days}'; expected an integer."}
    if abs(offset) > 36500:
        return {"ok": False, "error": f"offset_days '{offset}' exceeds safe range (-36500..36500)."}

    now_local = datetime.now()
    now_utc = datetime.now(timezone.utc)
    target = now_local.date() + timedelta(days=offset)
    return {
        "ok": True,
        "today_local_iso": now_local.date().isoformat(),
        "today_utc_iso": now_utc.date().isoformat(),
        "weekday": now_local.strftime("%A"),
        "offset_days": offset,
        "target_date_iso": target.isoformat(),
        "target_weekday": target.strftime("%A"),
    }
