"""Reloj de la aplicación.

Colombia no tiene horario de verano, así que basta un desfase fijo de -5 horas. Usarlo
así evita depender de la base de zonas horarias, que Windows no trae instalada.
"""

from datetime import UTC, date, datetime, timedelta, timezone

COLOMBIA = timezone(timedelta(hours=-5), "America/Bogota")


def now_utc() -> datetime:
    return datetime.now(UTC)


def now_utc_naive() -> datetime:
    """UTC sin zona, que es como MySQL guarda un DATETIME."""
    return now_utc().replace(tzinfo=None)


def today_in_colombia() -> date:
    """El "hoy" del negocio: un gasto de las 9 p. m. en Cartagena es de ese día, no del siguiente."""
    return datetime.now(COLOMBIA).date()
