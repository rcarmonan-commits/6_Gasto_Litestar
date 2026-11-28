"""Adaptador que implementa los puertos de gastos sobre MySQL/MariaDB (o SQLite)."""

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import sessionmaker

from app.adapters.output.persistence.sql.mysql.entities.gasto_entity import GastoEntity
from app.adapters.output.persistence.sql.mysql.mapper.gasto_persistence_mapper import (
    GastoPersistenceMapper as Mapper,
)
from app.common.helpers.clock import now_utc_naive
from app.domain.exceptions.gasto_exceptions import GastoNotFoundException
from app.domain.models.gasto import Gasto
from app.domain.models.gasto_search_criteria import GastoSearchCriteria, PageRequest
from app.domain.models.page_result import PageResult


class GastoPersistenceAdapter:
    def __init__(self, session_factory: sessionmaker) -> None:
        self._sessions = session_factory

    def save(self, gasto: Gasto) -> Gasto:
        request = Mapper.to_request(gasto)
        ahora = now_utc_naive()
        with self._sessions.begin() as session:
            if request.id is None:
                entity = GastoEntity(creado_en=ahora, actualizado_en=ahora)
                session.add(entity)
            else:
                entity = session.get(GastoEntity, request.id)
                if entity is None:
                    raise GastoNotFoundException(request.id)
                entity.actualizado_en = ahora
            Mapper.apply(request, entity)
            session.flush()
            return Mapper.to_domain(Mapper.to_response(entity))

    def find_by_id(self, gasto_id: int) -> Gasto | None:
        with self._sessions() as session:
            entity = session.get(GastoEntity, gasto_id)
            return Mapper.to_domain(Mapper.to_response(entity)) if entity else None

    def search(self, criteria: GastoSearchCriteria, page: PageRequest) -> PageResult[Gasto]:
        consulta = _filtrar(select(GastoEntity), criteria)
        with self._sessions() as session:
            total = session.scalar(select(func.count()).select_from(consulta.subquery())) or 0
            entities = session.scalars(
                consulta.order_by(GastoEntity.fecha.desc(), GastoEntity.id.desc())
                .offset(page.offset)
                .limit(page.size)
            ).all()
            items = [Mapper.to_domain(Mapper.to_response(e)) for e in entities]
        return PageResult(items=items, total=total, page=page.page, size=page.size)

    def find_all_matching(self, criteria: GastoSearchCriteria) -> list[Gasto]:
        consulta = _filtrar(select(GastoEntity), criteria).order_by(GastoEntity.id)
        with self._sessions() as session:
            return [Mapper.to_domain(Mapper.to_response(e)) for e in session.scalars(consulta).all()]

    def count_by_owner(self, username: str) -> int:
        with self._sessions() as session:
            return (
                session.scalar(
                    select(func.count())
                    .select_from(GastoEntity)
                    .where(GastoEntity.nombre_usuario == username)
                )
                or 0
            )

    def delete(self, gasto_id: int) -> None:
        with self._sessions.begin() as session:
            entity = session.get(GastoEntity, gasto_id)
            if entity is not None:
                session.delete(entity)


def _filtrar(consulta: Select, c: GastoSearchCriteria) -> Select:
    """Traduce los ocho filtros a SQL. Es la misma regla que GastoSearchCriteria.matches."""
    if c.nombre_usuario:
        consulta = consulta.where(GastoEntity.nombre_usuario == c.nombre_usuario.lower())
    if c.fecha_desde:
        consulta = consulta.where(GastoEntity.fecha >= c.fecha_desde)
    if c.fecha_hasta:
        consulta = consulta.where(GastoEntity.fecha <= c.fecha_hasta)
    if c.lugar:
        # autoescape: un % o un _ escrito por el usuario se busca literal, no como comodín.
        consulta = consulta.where(func.lower(GastoEntity.lugar).contains(c.lugar.lower(), autoescape=True))
    if c.tarifa_iva:
        consulta = consulta.where(GastoEntity.tarifa_iva == c.tarifa_iva.value)
    if c.monto_minimo is not None:
        consulta = consulta.where(GastoEntity.valor_total_con_iva >= c.monto_minimo)
    if c.monto_maximo is not None:
        consulta = consulta.where(GastoEntity.valor_total_con_iva <= c.monto_maximo)
    if c.texto:
        texto = c.texto.lower()
        consulta = consulta.where(
            or_(
                func.lower(func.coalesce(GastoEntity.descripcion, "")).contains(texto, autoescape=True),
                func.lower(GastoEntity.lugar).contains(texto, autoescape=True),
            )
        )
    return consulta
