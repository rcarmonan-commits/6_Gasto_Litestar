"""Un registro tal como lo devuelve la API de la TRM.

Ejemplo: {"valor": "3498.46", "unidad": "COP",
          "vigenciadesde": "2026-11-28T00:00:00.000", "vigenciahasta": "2026-11-30T00:00:00.000"}
"""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class TrmRecordResponse:
    valor: str
    unidad: str
    vigenciadesde: str
    vigenciahasta: str

    @classmethod
    def from_json(cls, data: dict[str, object]) -> "TrmRecordResponse":
        return cls(
            valor=str(data["valor"]),
            unidad=str(data.get("unidad", "COP")),
            vigenciadesde=str(data["vigenciadesde"]),
            vigenciahasta=str(data["vigenciahasta"]),
        )
