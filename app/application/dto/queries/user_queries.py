"""Consultas sobre cuentas: preguntas que no cambian nada (lado Q de CQRS)."""

from dataclasses import dataclass

from app.domain.value_objects.actor import Actor


@dataclass(frozen=True, slots=True)
class GetUserByIdQuery:
    actor: Actor
    user_id: int


@dataclass(frozen=True, slots=True)
class GetAllUsersQuery:
    actor: Actor
    page: int = 1
    size: int = 20


@dataclass(frozen=True, slots=True)
class GetProfileQuery:
    actor: Actor


@dataclass(frozen=True, slots=True)
class GetRecentEventsQuery:
    actor: Actor
    limit: int = 50
