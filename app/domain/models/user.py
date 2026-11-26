"""Cuenta de usuario del sistema."""

from dataclasses import dataclass, field, replace
from datetime import datetime

from app.domain.constants.user_role import UserRole
from app.domain.constants.user_status import UserStatus
from app.domain.value_objects.actor import Actor
from app.domain.value_objects.email_address import EmailAddress
from app.domain.value_objects.person_name import PersonName
from app.domain.value_objects.username import Username


@dataclass(slots=True)
class User:
    id: int | None
    username: Username
    name: PersonName
    email: EmailAddress
    # Solo existe el hash. La contraseña en claro nunca llega a este modelo.
    password_hash: str = field(repr=False)
    role: UserRole
    status: UserStatus
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @classmethod
    def create(
        cls,
        *,
        username: Username,
        name: PersonName,
        email: EmailAddress,
        password_hash: str,
        role: UserRole = UserRole.MEMBER,
        status: UserStatus = UserStatus.ACTIVE,
    ) -> "User":
        """Una cuenta nueva aún no tiene id: se lo asigna la base al guardarla."""
        return cls(
            id=None,
            username=username,
            name=name,
            email=email,
            password_hash=password_hash,
            role=role,
            status=status,
        )

    @property
    def is_admin(self) -> bool:
        return self.role is UserRole.ADMIN

    @property
    def is_active(self) -> bool:
        return self.status is UserStatus.ACTIVE

    @property
    def is_active_admin(self) -> bool:
        return self.is_admin and self.is_active

    def as_actor(self) -> Actor:
        if self.id is None:
            raise ValueError("Una cuenta sin guardar no puede actuar en el sistema")
        return Actor(user_id=self.id, username=self.username.value, role=self.role)

    def with_changes(self, **cambios: object) -> "User":
        """Devuelve una copia modificada; el username no está entre lo que se puede cambiar."""
        if "username" in cambios or "id" in cambios:
            raise ValueError("El usuario y el id de una cuenta no cambian")
        return replace(self, **cambios)
