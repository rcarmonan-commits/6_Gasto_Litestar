"""Pasos que comparten el registro público y el alta por administrador.

Viven aquí una sola vez para que las dos puertas de entrada apliquen exactamente las
mismas reglas de unicidad y de contraseña (principio DRY).
"""

from app.domain.constants.user_role import UserRole
from app.domain.constants.user_status import UserStatus
from app.domain.exceptions.user_exceptions import UserAlreadyExistsException
from app.domain.models.user import User
from app.domain.ports.output.password_hasher_port import PasswordHasherPort
from app.domain.ports.output.user_persistence_ports import (
    GetUserByEmailPort,
    GetUserByUsernamePort,
)
from app.domain.value_objects.email_address import EmailAddress
from app.domain.value_objects.person_name import PersonName
from app.domain.value_objects.plain_password import PlainPassword
from app.domain.value_objects.username import Username


class UserAccountSupport:
    def __init__(
        self,
        by_username: GetUserByUsernamePort,
        by_email: GetUserByEmailPort,
        hasher: PasswordHasherPort,
    ) -> None:
        self._by_username = by_username
        self._by_email = by_email
        self._hasher = hasher

    def build_new_user(
        self,
        *,
        username: str,
        name: str,
        email: str,
        password: str,
        role: UserRole,
        status: UserStatus,
    ) -> User:
        # Primero los objetos de valor: si un dato no sirve, se sabe antes de ir a la base.
        usuario = Username.of(username)
        correo = EmailAddress.of(email)
        nombre = PersonName.of(name)
        clave = PlainPassword.of(password)

        if self._by_username.find_by_username(usuario.value) is not None:
            raise UserAlreadyExistsException(f"El usuario '{usuario.value}' ya está registrado")
        self.ensure_email_available(correo)

        return User.create(
            username=usuario,
            name=nombre,
            email=correo,
            password_hash=self._hasher.hash(clave),
            role=role,
            status=status,
        )

    def ensure_email_available(self, correo: EmailAddress, owner_id: int | None = None) -> None:
        existente = self._by_email.find_by_email(correo.value)
        if existente is not None and existente.id != owner_id:
            raise UserAlreadyExistsException(f"El correo '{correo.value}' ya está registrado")

    def hash_password(self, raw: str) -> str:
        return self._hasher.hash(PlainPassword.of(raw))

    def password_matches(self, candidate: str, password_hash: str) -> bool:
        return self._hasher.verify(candidate, password_hash)
