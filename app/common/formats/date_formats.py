"""Formatos de fecha que la API acepta y devuelve."""

from datetime import date, datetime

# La API habla ISO 8601: 2026-11-28 para fechas y 2026-11-28T15:30:00Z para instantes.
ISO_DATE = "%Y-%m-%d"


def format_date(value: date) -> str:
    return value.strftime(ISO_DATE)


def format_instant(value: datetime | None) -> str | None:
    if value is None:
        return None
    return value.replace(microsecond=0).isoformat().replace("+00:00", "Z")
