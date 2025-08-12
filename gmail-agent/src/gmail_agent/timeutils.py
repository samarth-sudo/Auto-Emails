"""Timezone and datetime utilities for Gmail Agent."""

import os
from datetime import datetime
from typing import Optional

from dateutil import parser as dtparser
from dateutil import tz


def resolve_tz(env_var: str = "EMAIL_AGENT_TZ", override: Optional[str] = None):
    """Resolve timezone with priority: env_var > override > autodetect."""
    if override:
        return tz.gettz(override)
    elif os.getenv(env_var):
        return tz.gettz(os.getenv(env_var))
    else:
        return tz.gettz()  # auto-detect local timezone


def parse_when(s: str, tzinfo) -> datetime:
    """Parse datetime string to timezone-aware datetime.
    
    Accepts ISO format or YYYY-MM-DD HH:MM format.
    Treats naive datetimes as local timezone.
    """
    try:
        # Try parsing as ISO format first
        dt = dtparser.parse(s)
    except ValueError:
        # Try parsing as YYYY-MM-DD HH:MM format
        try:
            dt = datetime.strptime(s, '%Y-%m-%d %H:%M')
        except ValueError:
            raise ValueError(f"Invalid datetime format: {s}. Use YYYY-MM-DD HH:MM or ISO format")
    
    # If naive datetime, assume local timezone
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=tzinfo)
    
    return dt.astimezone(tzinfo)
