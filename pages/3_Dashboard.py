"""
Página: Dashboard — indicadores según el alcance del rol.
Los KPIs se calculan con filtrado por rol: un docente ve solo sus grupos.
"""
import streamlit as st
from security import auth
from repository import repositories as repo

u = auth.requiere_permiso("Dashboard")   # guard

st.title("Dashboard")
st.caption(f"Indicadores dentro de su alcance ({u.rol.value})")

per = repo.periodo_activo()
if not per:
    st.info("No hay período activo.")
    st.stop()

k = repo.kpis_globales(u, per["id_periodo"])
c1, c2, c3, c4 = st.columns(4)
c1.metric("Evaluaciones", k["n_eval"])
c2.metric("VAA promedio", k["vaa_prom"] if k["vaa_prom"] is not None else "—")
c3.metric("% Logrado", f"{k['pct_logrado']}%")
c4.metric("% Recuperación", f"{k['pct_refuerzo']}%")

st.divider()
st.subheader("Espacios en mi alcance")
asig = repo.asignaciones_de(u, per["id_periodo"])
for _, a in asig.iterrows():
    res = repo.resumen_asignacion(u, int(a["id_asignacion"]))
    with st.container(border=True):
        st.markdown(f"**{a['espacio']}** · {a['grupo']}")
        cc = st.columns(4)
        cc[0].metric("Evaluados", f"{res['evaluados']}/{res['total']}")
        cc[1].metric("VAA prom", res["vaa_prom"] if res["vaa_prom"] is not None else "—")
        cc[2].metric("Logrado", res["logrado"])
        cc[3].metric("Recuperación", res["recuperacion"])
