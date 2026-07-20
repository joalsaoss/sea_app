"""
Página de evaluaciones — ingreso y consulta de hitos H1/H2/H3.
"""

import streamlit as st
import pandas as pd
from database import (
    get_periodos, get_periodo_activo, get_espacios, get_ras,
    get_estudiantes, get_evaluaciones, upsert_evaluacion, delete_evaluacion,
    get_planillas,
)
from calculations import calc_vaa, nivel_vaa, bg_nivel, color_nivel

st.set_page_config(
    page_title="Evaluaciones — SEA",
    page_icon="📝",
    layout="wide",
)

st.title("📝 Evaluaciones")
st.caption("Ingreso y consulta de hitos H1 / H2 / H3 por resultado de aprendizaje")

# ── Sidebar: período y filtros ─────────────────────────────────────────────
with st.sidebar:
    st.markdown("### Período")
    periodos_df = get_periodos()
    periodo_activo = get_periodo_activo()
    opciones = periodos_df["codigo"].tolist() if not periodos_df.empty else []
    default_idx = 0
    if periodo_activo and periodo_activo["codigo"] in opciones:
        default_idx = opciones.index(periodo_activo["codigo"])
    sel_periodo = st.selectbox("Período", opciones, index=default_idx)
    id_periodo = int(periodos_df.loc[periodos_df["codigo"] == sel_periodo, "id_periodo"].iloc[0])

    st.divider()
    vista = st.radio("Vista", ["Consulta", "Ingreso manual", "Por espacio"])

# ═══════════════════════════════════════════════════════════════════════════
# VISTA: CONSULTA
# ═══════════════════════════════════════════════════════════════════════════
if vista == "Consulta":
    st.subheader("Consulta de evaluaciones")

    df_ev = get_evaluaciones(id_periodo)
    if df_ev.empty:
        st.info("No hay evaluaciones registradas para este período.")
        st.stop()

    # Filtros en columnas
    espacios_lista = ["Todos"] + sorted(df_ev["espacio"].unique().tolist())
    col_f1, col_f2 = st.columns(2)
    fil_esp = col_f1.selectbox("Espacio académico", espacios_lista)
    estudiantes_lista = ["Todos"] + sorted(df_ev["estudiante"].unique().tolist())
    fil_est = col_f2.selectbox("Estudiante", estudiantes_lista)

    df_filt = df_ev.copy()
    if fil_esp != "Todos":
        df_filt = df_filt[df_filt["espacio"] == fil_esp]
    if fil_est != "Todos":
        df_filt = df_filt[df_filt["estudiante"] == fil_est]

    st.caption(f"{len(df_filt)} registros encontrados")

    def nivel_badge(vaa):
        if vaa is None:
            return "—"
        n = nivel_vaa(vaa)
        bg = bg_nivel(n)
        fg = color_nivel(n)
        return f'<span style="background:{bg};color:{fg};padding:2px 8px;border-radius:8px;font-size:.78rem">{n}</span>'

    cols_show = ["estudiante", "espacio", "descripcion_ra", "h1", "h2", "h3", "vaa"]
    df_display = df_filt[cols_show].copy()
    df_display.columns = ["Estudiante", "Espacio", "Resultado de Aprendizaje", "H1", "H2", "H3", "VAA"]

    # Mostrar con color en VAA
    st.dataframe(
        df_display.style.apply(
            lambda col: [
                f"background-color:{bg_nivel(nivel_vaa(v))};color:{color_nivel(nivel_vaa(v))}"
                if col.name == "VAA" and pd.notna(v) else ""
                for v in col
            ],
            axis=0
        ).format({"H1": "{:.1f}", "H2": "{:.1f}", "H3": "{:.1f}", "VAA": "{:.2f}"}),
        use_container_width=True,
        height=500,
    )

    # Eliminar evaluación
    with st.expander("Eliminar evaluación"):
        id_del = st.number_input("ID de evaluación a eliminar", min_value=1, step=1)
        if st.button("Eliminar", type="secondary"):
            delete_evaluacion(int(id_del))
            st.success(f"Evaluación {id_del} eliminada.")
            st.rerun()


# ═══════════════════════════════════════════════════════════════════════════
# VISTA: INGRESO MANUAL
# ═══════════════════════════════════════════════════════════════════════════
elif vista == "Ingreso manual":
    st.subheader("Ingreso manual de evaluación")

    espacios_df = get_espacios()
    estudiantes_df = get_estudiantes()

    if espacios_df.empty:
        st.warning("No hay espacios académicos registrados.")
        st.stop()
    if estudiantes_df.empty:
        st.warning("No hay estudiantes registrados.")
        st.stop()

    with st.form("form_eval"):
        col1, col2 = st.columns(2)

        with col1:
            sel_esp = st.selectbox(
                "Espacio académico",
                espacios_df["nombre"].tolist(),
            )
            id_esp = int(espacios_df.loc[espacios_df["nombre"] == sel_esp, "id_espacio"].iloc[0])

            ras_df = get_ras(id_esp)
            if ras_df.empty:
                st.warning("Este espacio no tiene RAs registrados.")
                st.stop()
            sel_ra = st.selectbox(
                "Resultado de Aprendizaje",
                ras_df["descripcion_ra"].tolist(),
            )
            id_ra = int(ras_df.loc[ras_df["descripcion_ra"] == sel_ra, "id_ra"].iloc[0])

        with col2:
            sel_est = st.selectbox(
                "Estudiante",
                estudiantes_df["nombre"].tolist(),
            )
            id_est = int(estudiantes_df.loc[estudiantes_df["nombre"] == sel_est, "id_estudiante"].iloc[0])
            observacion = st.text_input("Observación (opcional)")

        st.markdown("**Hitos de evaluación**")
        niveles = {"Recuperación (1.5)": 1.5, "Comprensión (3.5)": 3.5, "Logrado (5.0)": 5.0}
        hc1, hc2, hc3 = st.columns(3)
        h1_sel = hc1.selectbox("H1 — Peso 20%", list(niveles.keys()), key="h1")
        h2_sel = hc2.selectbox("H2 — Peso 35%", list(niveles.keys()), key="h2")
        h3_sel = hc3.selectbox("H3 — Peso 45%", list(niveles.keys()), key="h3")

        h1 = niveles[h1_sel]
        h2 = niveles[h2_sel]
        h3 = niveles[h3_sel]
        vaa = calc_vaa(h1, h2, h3)
        nivel = nivel_vaa(vaa)
        bg = bg_nivel(nivel)
        fg = color_nivel(nivel)

        st.markdown(
            f"**VAA calculado:** "
            f'<span style="background:{bg};color:{fg};padding:3px 10px;'
            f'border-radius:8px;font-weight:600">{vaa:.2f} — {nivel}</span>',
            unsafe_allow_html=True,
        )

        submitted = st.form_submit_button("Guardar evaluación", type="primary")
        if submitted:
            upsert_evaluacion(id_est, id_ra, id_periodo, h1, h2, h3, observacion=observacion)
            st.success(f"Evaluación guardada. VAA = **{vaa:.2f}** ({nivel})")
            st.rerun()


# ═══════════════════════════════════════════════════════════════════════════
# VISTA: POR ESPACIO
# ═══════════════════════════════════════════════════════════════════════════
elif vista == "Por espacio":
    st.subheader("Evaluaciones por espacio académico")

    espacios_df = get_espacios()
    if espacios_df.empty:
        st.warning("No hay espacios registrados.")
        st.stop()

    sel_esp = st.selectbox("Espacio académico", espacios_df["nombre"].tolist())
    id_esp = int(espacios_df.loc[espacios_df["nombre"] == sel_esp, "id_espacio"].iloc[0])

    ras_df = get_ras(id_esp)
    df_ev = get_evaluaciones(id_periodo)
    df_esp_ev = df_ev[df_ev["espacio"] == sel_esp].copy() if not df_ev.empty else pd.DataFrame()

    col_info1, col_info2, col_info3 = st.columns(3)
    col_info1.metric("RAs del espacio", len(ras_df))
    if not df_esp_ev.empty:
        col_info2.metric("Estudiantes evaluados", df_esp_ev["id_estudiante"].nunique())
        col_info3.metric("VAA promedio", f"{df_esp_ev['vaa'].mean():.2f}")
    else:
        col_info2.metric("Estudiantes evaluados", 0)
        col_info3.metric("VAA promedio", "—")

    st.markdown("**Resultados de Aprendizaje**")
    st.dataframe(
        ras_df[["id_ra", "descripcion_ra", "dimension", "comp_icfes_asoc"]].rename(columns={
            "id_ra": "ID", "descripcion_ra": "Descripción RA",
            "dimension": "Dimensión", "comp_icfes_asoc": "Comp. ICFES",
        }),
        use_container_width=True,
        hide_index=True,
    )

    if not df_esp_ev.empty:
        st.markdown("**Evaluaciones registradas**")

        pivot = df_esp_ev.pivot_table(
            index="estudiante",
            columns="descripcion_ra",
            values="vaa",
            aggfunc="mean",
        ).round(2)

        st.dataframe(
            pivot.style.background_gradient(
                cmap="RdYlGn", vmin=1.5, vmax=5.0, axis=None
            ),
            use_container_width=True,
            height=400,
        )
    else:
        st.info("No hay evaluaciones registradas para este espacio en el período seleccionado.")

    # Formulario rápido por espacio
    st.divider()
    st.markdown("**Ingresar evaluación para este espacio**")
    estudiantes_df = get_estudiantes()
    with st.form("form_by_esp"):
        fc1, fc2 = st.columns(2)
        sel_est2 = fc1.selectbox("Estudiante", estudiantes_df["nombre"].tolist(), key="est2")
        id_est2 = int(estudiantes_df.loc[estudiantes_df["nombre"] == sel_est2, "id_estudiante"].iloc[0])

        sel_ra2 = fc2.selectbox("RA", ras_df["descripcion_ra"].tolist(), key="ra2")
        id_ra2 = int(ras_df.loc[ras_df["descripcion_ra"] == sel_ra2, "id_ra"].iloc[0])

        niveles2 = {"Recuperación (1.5)": 1.5, "Comprensión (3.5)": 3.5, "Logrado (5.0)": 5.0}
        fh1, fh2, fh3 = st.columns(3)
        h1s = fh1.selectbox("H1 (20%)", list(niveles2.keys()), key="fh1")
        h2s = fh2.selectbox("H2 (35%)", list(niveles2.keys()), key="fh2")
        h3s = fh3.selectbox("H3 (45%)", list(niveles2.keys()), key="fh3")

        if st.form_submit_button("Guardar", type="primary"):
            h1v, h2v, h3v = niveles2[h1s], niveles2[h2s], niveles2[h3s]
            upsert_evaluacion(id_est2, id_ra2, id_periodo, h1v, h2v, h3v)
            vaa2 = calc_vaa(h1v, h2v, h3v)
            st.success(f"Guardado. VAA = {vaa2:.2f} — {nivel_vaa(vaa2)}")
            st.rerun()
