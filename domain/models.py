"""
models.py — Dataclasses de dominio (opcional, para tipado explícito).
Se pueden adoptar progresivamente en el repositorio.
"""
from dataclasses import dataclass


@dataclass
class Estudiante:
    id_estudiante: int
    id_programa: int | None = None
    cohorte: str | None = None
    estado: str = "activo"


@dataclass
class Evaluacion:
    id_matricula: int
    id_ra: int
    h1: float | None = None
    h2: float | None = None
    h3: float | None = None
