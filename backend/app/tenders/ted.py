"""Live import from the TED Search API (https://api.ted.europa.eu/v3/notices/search, no API key).

TED's full-text search for SAP also returns notices that mention the word only in passing. A notice is kept only
when SAP appears in its title or procedure description; the rest is counted as skipped. The suggested technical fit
(0 to 5) follows simple, explainable rules and is only a starting point: people rate the technical fit themselves.
"""

import re
import time
from collections.abc import Iterator
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

import httpx
from sqlalchemy.orm import Session

from app.auth.models import User
from app.core.config import get_settings
from app.core.schemas import Schema
from app.tenders.schemas import ImportResult, TenderIn
from app.tenders.service import import_tenders

FIELDS = [
    "publication-number",
    "notice-type",
    "notice-title",
    "buyer-name",
    "buyer-city",
    "publication-date",
    "description-proc",
    "deadline-receipt-tender-date-lot",
    "deadline-receipt-tender-time-lot",
    "deadline-receipt-request-date-lot",
    "deadline-receipt-request-time-lot",
    "estimated-value-proc",
    "estimated-value-cur-proc",
    "classification-cpv",
    "procedure-type",
    "sme-lot",
    "links",
]
LANGUAGES = ("deu", "eng")
DASH = "\u2013"
PAGE_SIZE = 100
KINDS = {"cn": "competition", "pin": "planning", "can": "result", "veat": "result", "corr": "change"}
PROCEDURES = {
    "open": "Open procedure",
    "restricted": "Restricted procedure",
    "neg-w-call": "Negotiated procedure with call for competition",
    "neg-wo-call": "Negotiated procedure without call for competition",
    "comp-dial": "Competitive dialogue",
    "innovation": "Innovation partnership",
}
SAP = re.compile(r"\bSAP\b")
PLATFORM = re.compile(r"S/4\s?HANA|\bBTP\b|\bRISE\b|\bHANA\b|\bFiori\b|SuccessFactors|\bAriba\b|Analytics Cloud", re.I)
MODULES = re.compile(
    r"\b(EWM|TM|MM|SD|PP|PM|PS|QM|FI|CO|FI/CO|HCM|IS-U|BW|BW/4HANA|ABAP|Signavio|Cloud ALM|Employee Central)\b"
)
WORK = re.compile(
    r"Beratung|Implementierung|Einführung|Umsetzung|Migration|Betreuung|Weiterentwicklung|Unterstützung|"
    r"consult|implement|introduc|migrat|support",
    re.I,
)
IT_SERVICES = ("72",)


class TedFetchResult(Schema):
    received: int
    skipped_without_sap: int
    imported: ImportResult


class TedError(RuntimeError):
    """TED could not be reached or rejected the request."""


def _text(value: Any) -> str:
    """First text of a field that TED returns per language, preferring German, then English."""
    if isinstance(value, dict):
        for language in (*LANGUAGES, *value):
            if value.get(language):
                return _text(value[language])
        return ""
    if isinstance(value, list):
        return _text(value[0]) if value else ""
    return str(value or "").strip()


def _title(notice: dict[str, Any]) -> str:
    """TED titles read "country - category - title" (with en dashes); the part after the second is the buyer's."""
    full = _text(notice.get("notice-title"))
    parts = full.split(f" {DASH} ", 2)
    return parts[2].strip() if len(parts) == 3 and parts[2].strip() else full


def _deadline(notice: dict[str, Any]) -> str:
    """Earliest deadline over all lots, as local time "YYYY-MM-DDTHH:MM". Tenders first, then requests to take part."""
    for kind in ("tender", "request"):
        dates = notice.get(f"deadline-receipt-{kind}-date-lot") or []
        times = notice.get(f"deadline-receipt-{kind}-time-lot") or []
        found = []
        for i, raw in enumerate(dates):
            day = str(raw)[:10]
            clock = str(times[i])[:5] if i < len(times) and times[i] else ""
            found.append(f"{day}T{clock}" if clock else day)
        if found:
            return min(found)
    return ""


def _value(notice: dict[str, Any]) -> Decimal | None:
    currency = _text(notice.get("estimated-value-cur-proc"))
    raw = notice.get("estimated-value-proc")
    if raw in (None, "") or (currency and currency != "EUR"):
        return None
    try:
        return Decimal(str(raw[0] if isinstance(raw, list) else raw)).quantize(Decimal("0.01"), ROUND_HALF_UP)
    except (TypeError, ValueError, ArithmeticError):
        return None


def _sme(notice: dict[str, Any]) -> bool | None:
    values = [v for v in notice.get("sme-lot") or [] if isinstance(v, bool)]
    return any(values) if values else None


def _fit(title: str, description: str, cpv: list[str]) -> tuple[int, list[str]]:
    text = f"{title}\n{description}"
    reasons = []
    if SAP.search(title):
        reasons.append("SAP in the title")
    elif SAP.search(description):
        reasons.append("SAP in the description")
    if match := PLATFORM.search(text):
        reasons.append(match.group(0))
    if MODULES.search(text):
        reasons.append("module or topic named")
    if WORK.search(text):
        reasons.append("consulting or implementation work")
    if any(code.startswith(IT_SERVICES) for code in cpv):
        reasons.append("IT services category")
    points = len(reasons) + (1 if "SAP in the title" in reasons else 0)
    return min(points, 5), reasons


def to_tender(notice: dict[str, Any]) -> TenderIn | None:
    """Converts a TED search result into a tender, or None when SAP is not mentioned in title or description."""
    title = _title(notice)
    description = _text(notice.get("description-proc"))
    if not SAP.search(title) and not SAP.search(description):
        return None
    number = _text(notice.get("publication-number"))
    cpv = list(dict.fromkeys(str(c) for c in notice.get("classification-cpv") or []))
    fit, reasons = _fit(title, description, cpv)
    kind = KINDS.get(_text(notice.get("notice-type")).split("-")[0], "competition")
    links = notice.get("links") or {}
    url = (links.get("html") or {}).get("ENG") or f"https://ted.europa.eu/en/notice/-/detail/{number}"
    procedure = _text(notice.get("procedure-type"))
    city = _text(notice.get("buyer-city"))
    return TenderIn(
        id=number,
        kind=kind,
        title=title[:2000],
        buyer=_text(notice.get("buyer-name"))[:300],
        description=description[:5000],
        published=_text(notice.get("publication-date"))[:10] or None,
        deadline=_deadline(notice),
        value_eur=_value(notice),
        sme_suitable=_sme(notice),
        note=". ".join(p for p in (PROCEDURES.get(procedure, procedure), city, f"CPV {', '.join(cpv[:5])}") if p),
        url=url,
        fit=fit,
        fit_reasons=reasons,
    )


def search(
    client: httpx.Client, query: str, days: int, max_notices: int, pause: float = 0.5
) -> Iterator[dict[str, Any]]:
    """Yields raw notices published in the last `days` days, page by page in TED's iteration mode."""
    settings = get_settings()
    body: dict[str, Any] = {
        "query": f"({query}) AND publication-date>=today(-{days})",
        "fields": FIELDS,
        "limit": min(PAGE_SIZE, max_notices),
        "paginationMode": "ITERATION",
    }
    received = 0
    while received < max_notices:
        try:
            response = client.post(settings.ted_api_url, json=body, timeout=60)
        except httpx.HTTPError as error:
            raise TedError(f"TED could not be reached: {error}") from error
        if response.status_code != 200:
            raise TedError(f"TED answered {response.status_code}: {response.text[:500]}")
        data = response.json()
        notices = data.get("notices") or []
        for notice in notices[: max_notices - received]:
            received += 1
            yield notice
        token = data.get("iterationNextToken")
        if not token or len(notices) < body["limit"]:
            return
        body["iterationNextToken"] = token
        time.sleep(pause)


def make_client() -> httpx.Client:
    return httpx.Client(headers={"Accept": "application/json", "User-Agent": "sap-business-platform"})


def fetch(
    db: Session, user: User | None, days: int = 7, client: httpx.Client | None = None, pause: float = 0.5
) -> TedFetchResult:
    """Fetches notices of the last `days` days from TED and imports those that mention SAP."""
    settings = get_settings()
    own = client is None
    client = client or make_client()
    try:
        raw = list(search(client, settings.ted_query, days, settings.ted_max_notices, pause))
    finally:
        if own:
            client.close()
    tenders = [t for n in raw if (t := to_tender(n)) is not None]
    unique = list({t.id: t for t in tenders}.values())
    imported = import_tenders(db, unique, user)
    return TedFetchResult(received=len(raw), skipped_without_sap=len(raw) - len(tenders), imported=imported)
