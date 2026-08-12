"""
auth.py — Capa 1 (autenticación) y guard de sesión para Streamlit.
Hashing con hashlib+salt (sin dependencias externas). Para producción se
recomienda passlib/bcrypt o Entra ID (ver guía).
"""
from __future__ import annotations
import hashlib
import os

from security.rbac import UsuarioSesion, Rol, puede_ver


def hash_clave(clave: str, salt: str | None = None) -> str:
    """Devuelve 'salt$hash'. Si no se pasa salt, genera uno."""
    if salt is None:
        salt = os.urandom(8).hex()
    h = hashlib.sha256((salt + clave).encode()).hexdigest()
    return f"{salt}${h}"


def verifica_clave(clave: str, almacenado: str) -> bool:
    try:
        salt, _ = almacenado.split("$", 1)
    except ValueError:
        return False
    return hash_clave(clave, salt) == almacenado


# ── Guards de sesión (se usan en las páginas) ────────────────────────────
def usuario_actual():
    """Devuelve el UsuarioSesion en sesión, o None. Import perezoso de streamlit."""
    import streamlit as st
    return st.session_state.get("usuario")


def requiere_sesion() -> UsuarioSesion:
    import streamlit as st
    u = usuario_actual()
    if u is None:
        st.warning("Debe iniciar sesión.")
        st.stop()
    return u


def requiere_permiso(pagina: str) -> UsuarioSesion:
    """Guard: primera línea de cada página protegida."""
    import streamlit as st
    u = requiere_sesion()
    if not puede_ver(u.rol, pagina):
        st.error(f"Acceso denegado. Su rol ({u.rol.value}) no puede ver «{pagina}».")
        st.stop()
    return u


def cerrar_sesion():
    import streamlit as st
    st.session_state.pop("usuario", None)
