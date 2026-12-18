"""Business-time helpers. Deadlines and deletion dates use local time in the configured time zone."""

from datetime import date, datetime
from zoneinfo import ZoneInfo

from app.core.config import get_settings


def now() -> datetime:
    """Current local time without zone info, the form in which deadlines are stored."""
    return datetime.now(ZoneInfo(get_settings().timezone)).replace(tzinfo=None)


def today() -> date:
    return now().date()
