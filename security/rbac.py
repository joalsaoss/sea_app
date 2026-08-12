"""
rbac.py — Control de acceso basado en roles (3 capas).
Capa 1 (auth): en auth.py.  Capa 2 (guard de página) y Capa 3 (filtrado por rol): aquí.

Principio: ocultar en la UI NO es proteger. El filtrado real (filtro_por_rol) se aplica
en el repositorio, no escondiendo elementos en pantalla.
"""
from __future__ import annotations
from dataclasses import dataclass
from enum import Enum


class Rol(str, Enum):
    DOCENTE = "docente"
    COORDINADOR = "coordinador"
    DECANO = "decano"
    ADMIN = "admin"
    ANALISTA = "analista"


@dataclass
class UsuarioSesion:
    id_usuario: int
    correo: str
    nombre: str
    rol: Rol
    id_docente: int | None = None
    id_programa: int | None = None
    id_facultad: int | None = None
    ve_pii: bool = False


# Qué páginas puede ver cada rol (capa 2)
PERMISOS_PAGINA = {
    "Dashboard":     {Rol.DOCENTE, Rol.COORDINADOR, Rol.DECANO, Rol.ADMIN, Rol.ANALISTA},
    "Mis espacios":  {Rol.DOCENTE, Rol.COORDINADOR, Rol.ADMIN},
    "Calificar":     {Rol.DOCENTE, Rol.COORDINADOR, Rol.ADMIN},
    "Estudiantes":   {Rol.COORDINADOR, Rol.DECANO, Rol.ADMIN},
    "Administracion":{Rol.ADMIN},
}


def puede_ver(rol: Rol, pagina: str) -> bool:
    return rol in PERMISOS_PAGINA.get(pagina, set())


def filtro_por_rol(u: UsuarioSesion) -> tuple[str, dict]:
    """
    CAPA 3 — protección real. Devuelve (clausula_WHERE, params) que el repositorio
    concatena a sus consultas. El usuario NUNCA recibe filas fuera de su alcance.
    Las consultas deben exponer los alias esp (espacio) y asig (asignación).
    """
    if u.rol in (Rol.ADMIN, Rol.ANALISTA):
        return "1=1", {}
    if u.rol == Rol.DECANO:
        return "esp.id_programa IN (SELECT id_programa FROM programa WHERE id_facultad = :fac)", {"fac": u.id_facultad}
    if u.rol == Rol.COORDINADOR:
        return "esp.id_programa = :prog", {"prog": u.id_programa}
    if u.rol == Rol.DOCENTE:
        return "asig.id_docente = :doc", {"doc": u.id_docente}
    return "1=0", {}  # por defecto: nada


def enmascara_pii(u: UsuarioSesion, fila: dict) -> dict:
    """Enmascara datos personales si el rol no tiene ve_pii."""
    if u.ve_pii:
        return fila
    fila = dict(fila)
    for campo in ("nombre", "documento", "contacto"):
        if campo in fila and fila[campo] is not None:
            fila[campo] = "•••"
    return fila
