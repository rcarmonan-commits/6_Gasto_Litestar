"""Una página de resultados lista para devolver."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class PageResponse[T]:
    items: list[T]
    total: int
    page: int
    size: int
    pages: int
