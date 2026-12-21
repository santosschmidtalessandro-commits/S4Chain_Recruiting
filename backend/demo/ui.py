"""Shared widgets and helpers for the demo pages."""

from collections.abc import Callable, Iterable
from datetime import date
from typing import Any

import streamlit as st

from demo import api

NOT_SET = "Not set"


def ratings(card: dict, current: dict, key: str) -> dict:
    """One radio row per criterion. Returns ratings with None for 'not set'."""
    options = [None, *range(card["minimum"], card["maximum"] + 1)]
    values = {}
    for c in card["criteria"]:
        camel = to_camel(c["key"])
        values[camel] = st.radio(
            f"{c['label']} ({c['weight']}%)",
            options,
            options.index(current.get(camel)),
            format_func=lambda v: NOT_SET if v is None else str(v),
            horizontal=True,
            key=f"{key}-{camel}",
        )
    return values


def to_camel(name: str) -> str:
    head, *rest = name.split("_")
    return head + "".join(p.title() for p in rest)


def changes(before: dict, after: dict) -> dict:
    """Only the fields that differ, with ratings compared one by one."""
    out = {}
    for k, v in after.items():
        if isinstance(v, dict):
            sub = {s: x for s, x in v.items() if (before.get(k) or {}).get(s) != x}
            if sub:
                out[k] = sub
        elif before.get(k) != v:
            out[k] = v
    return out


def _label(value: Any) -> str:
    if value is None:
        return "–"
    if isinstance(value, bool):
        return "Yes" if value else "No"
    return str(value)


def pick(label: str, options: list, current: Any, key: str, optional: bool = False) -> Any:
    choices = [None, *options] if optional else list(options)
    index = choices.index(current) if current in choices else 0
    return st.selectbox(label, choices, index, key=key, format_func=_label)


def tags(label: str, current: Iterable[str], key: str) -> list[str]:
    raw = st.text_input(label, ", ".join(current), key=key, help="Separate entries with commas")
    return [t.strip() for t in raw.split(",") if t.strip()]


def day(label: str, current: str | None, key: str) -> str | None:
    value = st.date_input(label, date.fromisoformat(current) if current else None, key=key, format="DD.MM.YYYY")
    return value.isoformat() if value else None


def number(label: str, current: float | None, key: str, step: float = 50.0) -> float | None:
    value = st.number_input(label, min_value=0.0, value=current, step=step, key=key, placeholder="–")
    return float(value) if value is not None else None


def score_text(score: dict) -> str:
    low, high = score["low"], score["high"]
    return f"{low:g}" if low == high else f"{low:g}–{high:g}"


def run(action: Callable[[], Any], success: str | None = None) -> Any:
    """Runs an API call and shows errors in the page instead of a stack trace."""
    try:
        result = action()
    except api.SessionExpiredError as error:
        st.session_state.pop("token", None)
        st.warning(str(error))
        st.stop()
    except api.ApiError as error:
        st.error(str(error))
        return None
    if success:
        st.session_state.flash = success
    return result if result is not None else True


def show_flash() -> None:
    """Shows the confirmation of the last save, which survives the page refresh after saving."""
    message = st.session_state.pop("flash", None)
    if message:
        st.toast(message)


def bump(key: str) -> None:
    """Gives a form new widget keys so it shows saved values after a change."""
    st.session_state[key] = st.session_state.get(key, 0) + 1


def save_changes(path: str, before: dict, after: dict, success: str, counter: str) -> None:
    diff = changes(before, after)
    if not diff:
        st.info("Nothing was changed.")
    elif run(lambda: api.patch(path, diff), success):
        bump(counter)
        st.rerun()


def selected_row(event: Any, rows: list[dict]) -> dict | None:
    picked = event.selection.rows if event and event.selection else []
    return rows[picked[0]] if picked else None
