"""Current date and date-offset utility tool."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any


def run_current_date(offset_days: int = 0) -> dict[str, Any]:
    """Return current UTC/local date and optional target date with day offset."""
    now_local = datetime.now()
    now_utc = datetime.now(timezone.utc)
    offset = int(offset_days or 0)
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
