"""Una página de resultados: los elementos y cuántos hay en total."""

from dataclasses import dataclass
from math import ceil


@dataclass(frozen=True, slots=True)
class PageResult[T]:
    items: list[T]
    total: int
    page: int
    size: int

    @property
    def pages(self) -> int:
        return ceil(self.total / self.size) if self.size else 0
