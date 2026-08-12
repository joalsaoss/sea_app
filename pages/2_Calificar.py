"""
Página: Calificar — captura de hitos por estudiante y RA.
Reproduce la planilla: estudiante, ICFES normalizado, H1/H2/H3, VAA en vivo.
Cada guardado escribe directo en la base (equivalente al Patch de Power Apps).
"""
import streamlit as st
from security import auth
from security.rbac import enmascara_pii
from repository import repositories as repo
from domain import calculations as calc

u = auth.requiere_permiso("Calificar")   # guard

id_asig = st.session_state.get("asignacion_sel")
id_esp = st.session_state.get("espacio_sel")
if not id_asig:
    st.warning("Seleccione un espacio en «Mis espacios».")
    st.stop()

estudiantes = repo.estudiantes_de_asignacion(u, id_asig)
if estudiantes.empty:
    st.error("No tiene acceso a este espacio o no hay estudiantes.")
    st.stop()

ras = repo.ras_de_espacio(id_esp)
st.title("Calificar")
st.caption(f"{len(estudiantes)} estudiantes · {len(ras)} RA · califica H1/H2/H3 con {{1.5, 3.5, 5.0}}")

# Selección de RA a calificar
ra_opts = {f"{r['codigo']} — {r['descripcion'][:50]}": int(r["id_ra"]) for _, r in ras.iterrows()}
ra_label = st.selectbox("Resultado de Aprendizaje", list(ra_opts.keys()))
id_ra = ra_opts[ra_label]

st.divider()
OPC = [None, 1.5, 3.5, 5.0]

hdr = st.columns([3, 1, 1.2, 1.2, 1.2, 1.2])
for col, t in zip(hdr, ["Estudiante", "pond", "H1", "H2", "H3", "VAA"]):
    col.markdown(f"**{t}**")

for _, e in estudiantes.iterrows():
    fila = enmascara_pii(u, e.to_dict())
    ev = repo.evaluacion(int(e["id_matricula"]), id_ra) or {}
    pond = calc.icfes_a_escala_sea(e.get("puntaje_cien"))
    c = st.columns([3, 1, 1.2, 1.2, 1.2, 1.2])
    c[0].write(fila["nombre"])
    c[1].write(f"{pond:.2f}" if pond is not None else "—")

    def idx(v):
        return OPC.index(v) if v in OPC else 0
    h1 = c[2].selectbox("H1", OPC, index=idx(ev.get("h1")), key=f"h1_{e['id_matricula']}_{id_ra}", label_visibility="collapsed")
    h2 = c[3].selectbox("H2", OPC, index=idx(ev.get("h2")), key=f"h2_{e['id_matricula']}_{id_ra}", label_visibility="collapsed")
    h3 = c[4].selectbox("H3", OPC, index=idx(ev.get("h3")), key=f"h3_{e['id_matricula']}_{id_ra}", label_visibility="collapsed")
    vaa = calc.calc_vaa(h1, h2, h3)
    if vaa is not None:
        bg = calc.BG_SEMAFORO.get("Verde" if vaa >= 4.5 else "Amarillo" if vaa >= 3.0 else "Rojo")
        c[5].markdown(f"<div style='background:{bg};border-radius:4px;text-align:center;padding:4px'>{vaa:.2f}</div>", unsafe_allow_html=True)
    else:
        c[5].write("—")

st.divider()
if st.button("💾 Guardar calificaciones de este RA", type="primary"):
    n = 0
    for _, e in estudiantes.iterrows():
        k = f"_{e['id_matricula']}_{id_ra}"
        h1 = st.session_state.get(f"h1{k}"); h2 = st.session_state.get(f"h2{k}"); h3 = st.session_state.get(f"h3{k}")
        if h1 is not None or h2 is not None or h3 is not None:
            repo.guardar_evaluacion(u, int(e["id_matricula"]), id_ra, h1, h2, h3)
            n += 1
    st.success(f"Guardadas {n} calificaciones para {ra_label.split(' — ')[0]}.")
