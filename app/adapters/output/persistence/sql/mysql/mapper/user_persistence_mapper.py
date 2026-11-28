"""Traduce cuentas entre el dominio, los DTO de persistencia y la tabla."""

from datetime import UTC, datetime

from app.adapters.output.persistence.sql.mysql.dto.request.persistence_requests import (
    UserPersistenceRequest,
)
from app.adapters.output.persistence.sql.mysql.dto.response.persistence_responses import (
    UserPersistenceResponse,
)
from app.adapters.output.persistence.sql.mysql.entities.user_entity import UserEntity
from app.domain.constants.user_role import UserRole
from app.domain.constants.user_status import UserStatus
from app.domain.models.user import User
from app.domain.value_objects.email_address import EmailAddress
from app.domain.value_objects.person_name import PersonName
from app.domain.value_objects.username import Username


def as_utc(value: datetime) -> datetime:
    """La base guarda la hora en UTC sin zona; aquí se le vuelve a poner."""
    return value if value.tzinfo else value.replace(tzinfo=UTC)


class UserPersistenceMapper:
    @staticmethod
    def to_request(user: User) -> UserPersistenceRequest:
        return UserPersistenceRequest(
            id=user.id,
            username=user.username.value,
            nombre=user.name.value,
            email=user.email.value,
            password_hash=user.password_hash,
            rol=user.role.value,
            estado=user.status.value,
        )

    @staticmethod
    def apply(request: UserPersistenceRequest, entity: UserEntity) -> None:
        entity.username = request.username
        entity.nombre = request.nombre
        entity.email = request.email
        entity.password_hash = request.password_hash
        entity.rol = request.rol
        entity.estado = request.estado

    @staticmethod
    def to_response(entity: UserEntity) -> UserPersistenceResponse:
        return UserPersistenceResponse(
            id=entity.id,
            username=entity.username,
            nombre=entity.nombre,
            email=entity.email,
            password_hash=entity.password_hash,
            rol=entity.rol,
            estado=entity.estado,
            creado_en=entity.creado_en,
            actualizado_en=entity.actualizado_en,
        )

    @staticmethod
    def to_domain(row: UserPersistenceResponse) -> User:
        # Se reconstruyen los objetos de valor sin pasar por las reglas de creación:
        # lo que ya está guardado fue válido cuando se guardó.
        return User(
            id=row.id,
            username=Username(row.username),
            name=PersonName(row.nombre),
            email=EmailAddress(row.email),
            password_hash=row.password_hash,
            role=UserRole(row.rol),
            status=UserStatus(row.estado),
            created_at=as_utc(row.creado_en),
            updated_at=as_utc(row.actualizado_en),
        )
