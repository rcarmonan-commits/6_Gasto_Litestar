"""Adaptador que implementa los puertos de cuentas sobre MySQL/MariaDB (o SQLite).

Todas las consultas van parametrizadas por SQLAlchemy: ningún dato del usuario se pega
dentro del texto SQL, que es lo que abre la puerta a la inyección (OWASP A03).
"""

from sqlalchemy import func, select
from sqlalchemy.orm import sessionmaker

from app.adapters.output.persistence.sql.mysql.entities.user_entity import UserEntity
from app.adapters.output.persistence.sql.mysql.mapper.user_persistence_mapper import (
    UserPersistenceMapper as Mapper,
)
from app.common.helpers.clock import now_utc_naive
from app.domain.constants.user_role import UserRole
from app.domain.constants.user_status import UserStatus
from app.domain.exceptions.user_exceptions import UserNotFoundException
from app.domain.models.gasto_search_criteria import PageRequest
from app.domain.models.page_result import PageResult
from app.domain.models.user import User


class UserPersistenceAdapter:
    def __init__(self, session_factory: sessionmaker) -> None:
        self._sessions = session_factory

    def save(self, user: User) -> User:
        request = Mapper.to_request(user)
        ahora = now_utc_naive()
        with self._sessions.begin() as session:
            if request.id is None:
                entity = UserEntity(creado_en=ahora, actualizado_en=ahora)
                session.add(entity)
            else:
                entity = session.get(UserEntity, request.id)
                if entity is None:
                    raise UserNotFoundException(f"No existe una cuenta con id {request.id}")
                entity.actualizado_en = ahora
            Mapper.apply(request, entity)
            session.flush()  # aquí la base asigna el id
            return Mapper.to_domain(Mapper.to_response(entity))

    def find_by_id(self, user_id: int) -> User | None:
        with self._sessions() as session:
            entity = session.get(UserEntity, user_id)
            return Mapper.to_domain(Mapper.to_response(entity)) if entity else None

    def find_by_username(self, username: str) -> User | None:
        return self._find_one(UserEntity.username == username.lower())

    def find_by_email(self, email: str) -> User | None:
        return self._find_one(UserEntity.email == email.lower())

    def find_all(self, page: PageRequest) -> PageResult[User]:
        with self._sessions() as session:
            total = session.scalar(select(func.count()).select_from(UserEntity)) or 0
            entities = session.scalars(
                select(UserEntity).order_by(UserEntity.id).offset(page.offset).limit(page.size)
            ).all()
            items = [Mapper.to_domain(Mapper.to_response(e)) for e in entities]
        return PageResult(items=items, total=total, page=page.page, size=page.size)

    def count_by_role(self) -> dict[str, int]:
        with self._sessions() as session:
            filas = session.execute(select(UserEntity.rol, func.count()).group_by(UserEntity.rol)).all()
        return {rol: cantidad for rol, cantidad in filas}

    def count_active_admins(self) -> int:
        with self._sessions() as session:
            return (
                session.scalar(
                    select(func.count())
                    .select_from(UserEntity)
                    .where(UserEntity.rol == UserRole.ADMIN.value)
                    .where(UserEntity.estado == UserStatus.ACTIVE.value)
                )
                or 0
            )

    def delete(self, user_id: int) -> None:
        with self._sessions.begin() as session:
            entity = session.get(UserEntity, user_id)
            if entity is not None:
                session.delete(entity)

    def _find_one(self, condicion) -> User | None:  # noqa: ANN001
        with self._sessions() as session:
            entity = session.scalars(select(UserEntity).where(condicion)).first()
            return Mapper.to_domain(Mapper.to_response(entity)) if entity else None
