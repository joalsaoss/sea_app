"""
Página: Mis espacios — el docente ve los espacios que puede calificar.
Aplica el guard de permiso y el filtrado por rol (capa 3) vía el repositorio.
"""
import streamlit as st
from security import auth
from repository import repositories as repo

u = auth.requiere_permiso("Mis espacios")   # guard: primera línea

st.title("Mis espacios")
st.caption(f"{u.nombre} · rol {u.rol.value}")

per = repo.periodo_activo()
asignaciones = repo.asignaciones_de(u, per["id_periodo"] if per else None)

if asignaciones.empty:
    st.info("No tiene espacios asignados en el período activo.")
    st.stop()

for _, a in asignaciones.iterrows():
    res = repo.resumen_asignacion(u, int(a["id_asignacion"]))
    total = res["total"] or 1
    pct = int(res["evaluados"] / total * 100)
    with st.container(border=True):
        c1, c2, c3 = st.columns([3, 2, 1])
        with c1:
            st.markdown(f"### {a['espacio']}")
            st.caption(f"Sem {a['semestre']} · Tercio {a['tercio']} · Grupo {a['grupo']} · {a['n_estudiantes']} estudiantes")
        with c2:
            st.progress(pct / 100, text=f"{pct}% evaluado ({res['evaluados']}/{res['total']})")
        with c3:
            if st.button("Calificar ▸", key=f"btn_{a['id_asignacion']}"):
                st.session_state["asignacion_sel"] = int(a["id_asignacion"])
                st.session_state["espacio_sel"] = int(a["id_espacio"])
                st.switch_page("pages/2_Calificar.py")
