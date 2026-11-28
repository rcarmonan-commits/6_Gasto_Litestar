"""Comandos sobre cuentas: intenciones de cambiar el estado del sistema (lado C de CQRS)."""

from dataclasses import dataclass, field

from app.domain.value_objects.actor import Actor


@dataclass(frozen=True, slots=True)
class RegisterUserCommand:
    """Registro público: cualquiera crea su cuenta, siempre como MEMBER."""

    username: str
    name: str
    email: str
    password: str = field(repr=False)


@dataclass(frozen=True, slots=True)
class CreateUserCommand:
    """Alta hecha por un administrador, que sí elige el rol y el estado."""

    actor: Actor
    username: str
    name: str
    email: str
    password: str = field(repr=False)
    role: str = "MEMBER"
    status: str = "ACTIVE"


@dataclass(frozen=True, slots=True)
class UpdateUserCommand:
    """Cambios de un administrador sobre cualquier cuenta. None significa "no tocar"."""

    actor: Actor
    user_id: int
    name: str | None = None
    email: str | None = None
    password: str | None = field(default=None, repr=False)
    role: str | None = None
    status: str | None = None


@dataclass(frozen=True, slots=True)
class UpdateProfileCommand:
    """Cambios de una persona sobre su propia cuenta: nunca rol ni estado."""

    actor: Actor
    name: str | None = None
    email: str | None = None
    current_password: str | None = field(default=None, repr=False)
    new_password: str | None = field(default=None, repr=False)


@dataclass(frozen=True, slots=True)
class DeleteUserCommand:
    actor: Actor
    user_id: int
