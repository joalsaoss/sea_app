"""
app.py — Punto de entrada del SEA. Login y arranque.
La navegación por páginas la maneja Streamlit (carpeta pages/).
Cada página protegida llama a auth.requiere_permiso() como primera línea.
"""
import streamlit as st

from config import settings
from repository.db import init_db
from repository.seed import sembrar
from repository import repositories as repo
from security import auth

st.set_page_config(page_title=settings.APP_NOMBRE, page_icon="📊", layout="wide")

# Arranque: crea el esquema y siembra si está vacío (idempotente)
init_db()
sembrar()


def pantalla_login():
    st.title("📊 " + settings.APP_NOMBRE)
    st.caption(f"Modelo v{settings.APP_VERSION} · Inicio de sesión")
    with st.form("login"):
        correo = st.text_input("Correo institucional", value="")
        clave = st.text_input("Contraseña", type="password", value="")
        ok = st.form_submit_button("Ingresar", type="primary")
    if ok:
        u = repo.autenticar(correo.strip(), clave)
        if u is None:
            st.error("Credenciales inválidas o usuario inactivo.")
        else:
            st.session_state["usuario"] = u
            st.rerun()

    with st.expander("Usuarios de prueba (demo)"):
        st.markdown(
            "- **docente1@usta.edu.co** — docente, Ing. Electrónica (ve solo sus espacios)\n"
            "- **docente4@usta.edu.co** — docente, Ing. de Sistemas (ve solo sus espacios)\n"
            "- **coordinador@usta.edu.co** — coordinador, Ing. Electrónica (ve su programa)\n"
            "- **coordinador2@usta.edu.co** — coordinador, Ing. de Sistemas (ve su programa)\n"
            "- **decano@usta.edu.co** — decano (ve su facultad, ambos programas)\n"
            "- **admin@usta.edu.co** — ve todo\n"
            "- **analista@usta.edu.co** — ve todo, sin datos personales\n\n"
            "Contraseña para todos: `clave123`")


def barra_lateral(u):
    with st.sidebar:
        st.markdown(f"**{u.nombre}**")
        st.caption(f"Rol: {u.rol.value}")
        if st.button("Cerrar sesión"):
            auth.cerrar_sesion()
            st.rerun()


u = auth.usuario_actual()
if u is None:
    pantalla_login()
else:
    barra_lateral(u)
    st.title("Bienvenido, " + u.nombre.split()[0])
    st.write("Use el menú de la izquierda para navegar.")
    per = repo.periodo_activo()
    if per:
        st.info(f"Período activo: **{per['codigo']}**")
    st.markdown(
        "- **Mis espacios** — los espacios que puede calificar\n"
        "- **Calificar** — captura de hitos por estudiante y RA\n"
        "- **Dashboard** — indicadores según su alcance")
