"""
Pagina: Dashboard diferenciado por rol.
El mismo dato base se presenta con distinto grano y foco segun el rol:
  docente     -> operativo: estudiantes concretos en riesgo
  coordinador -> tactico: comparacion entre espacios de su programa
  decano      -> estrategico: comparacion entre programas de su facultad
Cada consulta respeta el filtrado por rol (capa 3).
"""
import streamlit as st
from security import auth
from security.rbac import Rol
from repository import repositories as repo

u = auth.requiere_permiso("Dashboard")

st.title("Dashboard")
per = repo.periodo_activo()
if not per:
    st.info("No hay periodo activo.")
    st.stop()
pid = per["id_periodo"]


def vista_docente():
    st.caption(f"{u.nombre} - vista operativa (sus estudiantes)")
    d = repo.dash_docente(u, pid)
    if d.get("vacio"):
        st.info("Aun no hay evaluaciones en sus espacios.")
        return
    c1, c2 = st.columns(2)
    c1.metric("VAA promedio de sus grupos", d["vaa_prom"])
    c2.metric("Estudiantes en recuperacion", d["n_riesgo"])
    st.subheader("Estudiantes que necesitan refuerzo")
    st.caption("Ordenados por VAA (mas bajo primero). Su lista de accion.")
    if d["n_riesgo"]:
        st.dataframe(d["en_riesgo"], use_container_width=True, hide_index=True,
                     column_config={"vaa": st.column_config.NumberColumn("VAA", format="%.2f")})
    else:
        st.success("Ningun estudiante en recuperacion.")
    st.subheader("Promedio de VAA por RA")
    st.caption("Donde el grupo esta mas flojo, por resultado de aprendizaje.")
    st.bar_chart(d["por_ra"], color="#534AB7", height=220)


def vista_coordinador():
    st.caption(f"{u.nombre} - vista tactica (espacios de su programa)")
    d = repo.dash_coordinador(u, pid)
    if d.get("vacio"):
        st.info("Aun no hay evaluaciones en su programa.")
        return
    c1, c2 = st.columns(2)
    c1.metric("VAA promedio del programa", d["vaa_prom"])
    c2.metric("Espacios con evaluacion", d["n_espacios"])
    st.subheader("Comparacion entre espacios")
    st.caption("Que espacio va rezagado. Ordenados de menor a mayor VAA.")
    g = d["por_espacio"]
    st.bar_chart(g["vaa_prom"], color="#0F6E56", height=260)
    st.dataframe(g, use_container_width=True,
                 column_config={
                     "vaa_prom": st.column_config.NumberColumn("VAA prom", format="%.2f"),
                     "evaluaciones": st.column_config.NumberColumn("Evaluaciones"),
                     "pct_recuperacion": st.column_config.NumberColumn("% Recuperacion", format="%.1f%%"),
                 })


def vista_decano():
    st.caption(f"{u.nombre} - vista estrategica (programas de su facultad)")
    d = repo.dash_decano(u, pid)
    if d.get("vacio"):
        st.info("Aun no hay evaluaciones en su facultad.")
        return
    c1, c2 = st.columns(2)
    c1.metric("VAA promedio de la facultad", d["vaa_prom"])
    c2.metric("Programas evaluados", d["n_programas"])
    st.subheader("Comparacion entre programas")
    st.caption("Que programa necesita apoyo. VAA promedio por programa.")
    g = d["por_programa"]
    st.bar_chart(g["vaa_prom"], color="#185FA5", height=240)
    st.subheader("Brecha promedio (VAA menos ICFES)")
    st.caption("Valor agregado del programa respecto al diagnostico de ingreso.")
    st.bar_chart(g["brecha_prom"], color="#BA7517", height=220)
    st.dataframe(g, use_container_width=True,
                 column_config={
                     "vaa_prom": st.column_config.NumberColumn("VAA prom", format="%.2f"),
                     "brecha_prom": st.column_config.NumberColumn("Brecha", format="%.2f"),
                     "pct_recuperacion": st.column_config.NumberColumn("% Recuperacion", format="%.1f%%"),
                 })


if u.rol == Rol.DOCENTE:
    vista_docente()
elif u.rol == Rol.COORDINADOR:
    vista_coordinador()
elif u.rol == Rol.DECANO:
    vista_decano()
elif u.rol == Rol.ADMIN:
    st.caption("Vista de administracion (comparacion de programas)")
    vista_decano()
else:
    st.caption("Vista analitica (agregados sin datos personales)")
    vista_coordinador()
