"""Consulta que se le hace a la API de datos.gov.co (lenguaje SoQL de Socrata)."""

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True, slots=True)
class TrmQueryRequest:
    dia: date

    def to_params(self) -> dict[str, str]:
        # La fecha sale de un objeto date, nunca de texto del usuario: no hay forma de
        # inyectar nada en la consulta SoQL.
        instante = f"{self.dia.isoformat()}T00:00:00.000"
        return {
            "$where": f"vigenciadesde <= '{instante}' AND vigenciahasta >= '{instante}'",
            "$order": "vigenciadesde DESC",
            "$limit": "1",
        }
