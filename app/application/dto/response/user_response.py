"""Respuestas sobre cuentas. No existe un campo de contraseña ni de hash: no hay cómo filtrarlo."""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class UserResponse:
    id: int
    username: str
    name: str
    email: str
    role: str
    status: str
    created_at: datetime | None
    updated_at: datetime | None


@dataclass(frozen=True, slots=True)
class TokenResponse:
    access_token: str
    token_type: str
    expires_in: int
    user: UserResponse


@dataclass(frozen=True, slots=True)
class EventResponse:
    name: str
    occurred_at: datetime
    performed_by: str | None
    payload: dict[str, object]
